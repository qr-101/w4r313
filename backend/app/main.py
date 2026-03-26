from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime, timedelta
import asyncpg
import os
import uuid
import bcrypt
from jose import JWTError, jwt

app = FastAPI(title="ConflictRadar API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ إعدادات JWT ============
SECRET_KEY = "conflictradar_secret_key_2024"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": user_id, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None

# ============ Database ============
async def get_db():
    return await asyncpg.connect(
        host=os.getenv("POSTGRES_HOST", "postgres"),
        port=int(os.getenv("POSTGRES_PORT", 5432)),
        user=os.getenv("POSTGRES_USER", "conflict_user"),
        password=os.getenv("POSTGRES_PASSWORD", "conflict_pass_2024"),
        database=os.getenv("POSTGRES_DB", "conflictradar")
    )

# ============ Models ============
class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: Optional[str]
    role: str
    status: str

class EventResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    event_type: str
    severity: str
    lat: Optional[float]
    lng: Optional[float]
    location_name: Optional[str]
    country_code: Optional[str]
    occurred_at: datetime
    status: str

# ============ Auth Endpoints ============
@app.post("/api/auth/register", response_model=UserResponse)
async def register(user_data: UserRegister):
    conn = await get_db()
    try:
        existing = await conn.fetchrow("SELECT id FROM users WHERE email = $1", user_data.email)
        if existing:
            raise HTTPException(400, "Email already registered")
        
        existing = await conn.fetchrow("SELECT id FROM users WHERE username = $1", user_data.username)
        if existing:
            raise HTTPException(400, "Username already taken")
        
        user_id = uuid.uuid4()
        password_hash = hash_password(user_data.password)
        
        await conn.execute("""
            INSERT INTO users (id, email, username, password_hash, full_name, role, status)
            VALUES ($1, $2, $3, $4, $5, 'free', 'active')
        """, user_id, user_data.email, user_data.username, password_hash, user_data.full_name)
        
        user = await conn.fetchrow(
            "SELECT id, email, username, full_name, role, status FROM users WHERE id = $1", user_id
        )
        return dict(user)
    finally:
        await conn.close()


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(login_data: UserLogin):
    conn = await get_db()
    try:
        user = await conn.fetchrow("SELECT * FROM users WHERE username = $1 OR email = $1", login_data.username)
        
        if not user:
            raise HTTPException(401, "Invalid credentials")
        
        if not verify_password(login_data.password, user["password_hash"]):
            raise HTTPException(401, "Invalid credentials")
        
        if user["status"] != "active":
            raise HTTPException(403, "Account is not active")
        
        access_token = create_token(str(user["id"]))
        return {"access_token": access_token, "token_type": "bearer"}
    finally:
        await conn.close()


@app.get("/api/auth/me")
async def get_me(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(401, "Not authenticated")
    
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    payload = decode_token(token)
    
    if not payload:
        raise HTTPException(401, "Invalid token")
    
    user_id = payload.get("sub")
    conn = await get_db()
    user = await conn.fetchrow(
        "SELECT id, email, username, full_name, role, status FROM users WHERE id = $1", user_id
    )
    await conn.close()
    
    if not user:
        raise HTTPException(401, "User not found")
    
    return dict(user)


# ============ Public Endpoints ============
@app.get("/")
async def root():
    return {"name": "ConflictRadar API", "version": "1.0.0", "status": "operational"}


@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/api/events", response_model=List[EventResponse])
async def get_events(limit: int = 50):
    conn = await get_db()
    try:
        rows = await conn.fetch("SELECT * FROM events ORDER BY occurred_at DESC LIMIT $1", limit)
        events = []
        for row in rows:
            events.append(EventResponse(
                id=str(row["id"]),
                title=row["title"],
                description=row["description"],
                event_type=row["event_type"],
                severity=row["severity"],
                lat=row["lat"],
                lng=row["lng"],
                location_name=row["location_name"],
                country_code=row["country_code"],
                occurred_at=row["occurred_at"],
                status=row["status"]
            ))
        return events
    finally:
        await conn.close()


@app.get("/api/stats")
async def get_stats():
    conn = await get_db()
    try:
        total_events = await conn.fetchval("SELECT COUNT(*) FROM events")
        confirmed_events = await conn.fetchval("SELECT COUNT(*) FROM events WHERE status = 'confirmed'")
        critical_events = await conn.fetchval("SELECT COUNT(*) FROM events WHERE severity IN ('critical', 'emergency')")
        active_users = await conn.fetchval("SELECT COUNT(*) FROM users WHERE status = 'active'")
        
        return {
            "total_events": total_events,
            "confirmed_events": confirmed_events,
            "critical_events": critical_events,
            "active_users": active_users,
            "timestamp": datetime.now().isoformat()
        }
    finally:
        await conn.close()


# ============ WebSocket ============
from fastapi import WebSocket, WebSocketDisconnect

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

# إضافة CORS بشكل صريح
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ Military Assets API (محدث) ============
@app.get("/api/assets/military")
async def get_military_assets():
    """جلب الأصول العسكرية (طائرات وسفن)"""
    conn = await get_db()
    try:
        rows = await conn.fetch("""
            SELECT 
                id, 
                asset_type as type, 
                identifier, 
                model, 
                ST_Y(current_location::geometry) as lat,
                ST_X(current_location::geometry) as lng,
                country_code as country,
                last_seen
            FROM military_assets
            WHERE is_active = true
            AND last_seen > NOW() - INTERVAL '24 hours'
        """)
        
        assets = []
        for row in rows:
            assets.append({
                'id': str(row['id']),
                'type': row['type'],
                'identifier': row['identifier'],
                'model': row['model'],
                'lat': float(row['lat']) if row['lat'] else None,
                'lng': float(row['lng']) if row['lng'] else None,
                'country': row['country'],
                'last_seen': row['last_seen'].isoformat() if row['last_seen'] else None
            })
        
        return assets
    except Exception as e:
        logger.error(f"Error fetching military assets: {e}")
        return []
    finally:
        await conn.close()

# ============ Subscription API ============
from app.services.subscription import SubscriptionService, SUBSCRIPTION_PLANS

@app.get("/api/subscription/plans")
async def get_plans():
    """الحصول على قائمة خطط الاشتراك"""
    return {
        "plans": {
            "free": {
                "name": SUBSCRIPTION_PLANS['free']['name'],
                "price_monthly": 0,
                "price_yearly": 0,
                "features": SUBSCRIPTION_PLANS['free']['features']
            },
            "signal": {
                "name": SUBSCRIPTION_PLANS['signal']['name'],
                "price_monthly": 4.90,
                "price_yearly": 49.00,
                "features": SUBSCRIPTION_PLANS['signal']['features']
            },
            "strategic": {
                "name": SUBSCRIPTION_PLANS['strategic']['name'],
                "price_monthly": 9.90,
                "price_yearly": 99.00,
                "features": SUBSCRIPTION_PLANS['strategic']['features']
            }
        }
    }


@app.get("/api/subscription/me")
async def get_my_subscription(authorization: Optional[str] = None):
    """الحصول على معلومات اشتراك المستخدم الحالي"""
    if not authorization:
        return {"plan": "free", "status": "active", "features": SUBSCRIPTION_PLANS['free']['features']}
    
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    payload = decode_token(token)
    
    if not payload:
        return {"plan": "free", "status": "active", "features": SUBSCRIPTION_PLANS['free']['features']}
    
    user_id = payload.get("sub")
    subscription = await SubscriptionService.get_user_subscription(user_id)
    
    return subscription


@app.post("/api/subscription/checkout")
async def create_checkout(data: dict, authorization: Optional[str] = None):
    """إنشاء جلسة دفع جديدة"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    payload = decode_token(token)
    
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    plan = data.get("plan", "free")
    interval = data.get("interval", "monthly")
    
    session = await SubscriptionService.create_checkout_session(user_id, plan, interval)
    
    if not session:
        raise HTTPException(status_code=400, detail="Failed to create checkout session")
    
    return {
        "session_id": session['id'],
        "checkout_url": session['url'],
        "amount": session.get('amount', 0)
    }
