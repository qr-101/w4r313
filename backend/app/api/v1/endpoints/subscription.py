"""
Subscription API Endpoints
نقاط نهاية API للاشتراكات والدفع
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from typing import Optional
from pydantic import BaseModel
import logging

from app.api.deps import get_current_user
from app.services.subscription import SubscriptionService, SUBSCRIPTION_PLANS

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/subscription", tags=["subscription"])


class CheckoutRequest(BaseModel):
    plan: str  # free, signal, strategic
    interval: str = 'monthly'  # monthly, yearly


class SubscriptionResponse(BaseModel):
    plan: str
    status: str
    start_date: Optional[str]
    end_date: Optional[str]
    features: dict


@router.get("/plans")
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


@router.post("/checkout")
async def create_checkout(
    data: CheckoutRequest,
    current_user: dict = Depends(get_current_user)
):
    """إنشاء جلسة دفع جديدة"""
    session = await SubscriptionService.create_checkout_session(
        user_id=current_user['id'],
        plan=data.plan,
        interval=data.interval
    )
    
    if not session:
        raise HTTPException(status_code=400, detail="Failed to create checkout session")
    
    return {
        "session_id": session['id'],
        "checkout_url": session['url'],
        "amount": session.get('amount', 0)
    }


@router.get("/me", response_model=SubscriptionResponse)
async def get_my_subscription(
    current_user: dict = Depends(get_current_user)
):
    """الحصول على معلومات اشتراك المستخدم الحالي"""
    subscription = await SubscriptionService.get_user_subscription(
        user_id=current_user['id']
    )
    
    return SubscriptionResponse(
        plan=subscription['plan'],
        status=subscription['status'],
        start_date=subscription.get('start_date'),
        end_date=subscription.get('end_date'),
        features=subscription['features']
    )


@router.post("/webhook")
async def stripe_webhook(request: Request):
    """معالجة webhook من Stripe"""
    payload = await request.json()
    sig_header = request.headers.get('stripe-signature')
    
    result = await SubscriptionService.handle_webhook(payload, sig_header)
    
    if result['status'] == 'error':
        raise HTTPException(status_code=400, detail=result['message'])
    
    return result
