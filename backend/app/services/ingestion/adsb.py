"""
ADSB Exchange Aircraft Tracker
رصد الطائرات العسكرية من ADSB Exchange API
"""

import httpx
import logging
import asyncio
import asyncpg
import os
from datetime import datetime
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class ADSBTracker:
    """تتبع الطائرات العسكرية باستخدام ADSB Exchange"""
    
    def __init__(self):
        self.base_url = "https://public-api.adsbexchange.com/VirtualRadar/AircraftList.json"
        self.military_icao_prefixes = [
            'AE', 'AD', 'A9', 'A8', 'A6', 'A4', 'A2', 'A0',  # USA
            '3E', '3F',  # Russia
            '4B',  # Turkey
            '73',  # China
            '76',  # China
            '78',  # China
            '71',  # China
            '7C',  # Australia
            'C2',  # Canada
            '43',  # UK
            '3B',  # France
            '3C',  # Germany
            '4D',  # Israel
            '4C',  # Jordan
            '4A',  # Iran
            '72',  # India
            '74',  # Pakistan
        ]
        
        self.military_operators = [
            'AIR FORCE', 'NAVY', 'ARMY', 'MILITARY', 'GUARD',
            'DEFENSE', 'AIRFORCE', 'AIR FORCE', 'NAVY',
            'ARMY', 'MARINE', 'COAST GUARD', 'BORDER'
        ]
    
    async def fetch_aircraft(self, lat: float = 33.0, lng: float = 35.0, radius: int = 1000) -> List[Dict[str, Any]]:
        """
        جلب بيانات الطائرات من ADSB Exchange
        
        Args:
            lat: خط العرض المركز
            lng: خط الطول المركز
            radius: نصف القطر بالكيلومتر
            
        Returns:
            قائمة الطائرات العسكرية
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                params = {
                    'lat': lat,
                    'lng': lng,
                    'fDstL': 0,
                    'fDstU': radius,
                    'fAltL': 0,
                    'fAltU': 50000,
                    'dataSource': 0,
                }
                
                response = await client.get(self.base_url, params=params)
                data = response.json()
                
                return self._filter_military_aircraft(data.get('acList', []))
                
        except Exception as e:
            logger.error(f"Error fetching ADSB data: {e}")
            return []
    
    def _filter_military_aircraft(self, aircraft_list: List[Dict]) -> List[Dict]:
        """فلترة الطائرات العسكرية"""
        military_aircraft = []
        
        for ac in aircraft_list:
            icao = ac.get('Icao', '').upper()
            operator = ac.get('Op', '').upper()
            callsign = ac.get('Call', '').upper()
            
            # التحقق من الرموز العسكرية
            is_military = any(icao.startswith(prefix) for prefix in self.military_icao_prefixes)
            
            # التحقق من المشغل العسكري
            is_military = is_military or any(op in operator for op in self.military_operators)
            
            # التحقق من علامة النداء العسكرية
            is_military = is_military or any(op in callsign for op in ['AF', 'NAVY', 'ARMY', 'RFF'])
            
            if is_military and ac.get('Lat') and ac.get('Long'):
                military_aircraft.append({
                    'type': 'aircraft',
                    'identifier': ac.get('Reg', ac.get('Icao', 'Unknown')),
                    'model': ac.get('Type', ac.get('Mdl', 'Unknown')),
                    'lat': ac.get('Lat'),
                    'lng': ac.get('Long'),
                    'altitude': ac.get('Alt', 0),
                    'speed': ac.get('Spd', 0),
                    'heading': ac.get('Trak', 0),
                    'country': ac.get('Cou', 'Unknown'),
                    'callsign': ac.get('Call', ''),
                    'timestamp': datetime.now(),
                    'is_military': True
                })
        
        return military_aircraft
    
    async def save_to_database(self, aircraft_list: List[Dict[str, Any]]):
        """حفظ الطائرات في قاعدة البيانات"""
        if not aircraft_list:
            return
        
        try:
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            for ac in aircraft_list:
                await conn.execute("""
                    INSERT INTO military_assets (asset_type, identifier, model, lat, lng, 
                                                 altitude_meters, speed_knots, heading_degrees,
                                                 country_code, last_seen, is_active)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, true)
                    ON CONFLICT (identifier) DO UPDATE SET
                        lat = EXCLUDED.lat,
                        lng = EXCLUDED.lng,
                        altitude_meters = EXCLUDED.altitude_meters,
                        speed_knots = EXCLUDED.speed_knots,
                        heading_degrees = EXCLUDED.heading_degrees,
                        last_seen = EXCLUDED.last_seen,
                        is_active = true
                """, 
                    ac['type'],
                    ac['identifier'],
                    ac['model'],
                    ac['lat'],
                    ac['lng'],
                    ac.get('altitude', 0),
                    ac.get('speed', 0),
                    ac.get('heading', 0),
                    ac['country'],
                    ac['timestamp']
                )
            
            await conn.close()
            logger.info(f"✅ Saved {len(aircraft_list)} military aircraft")
            
        except Exception as e:
            logger.error(f"Error saving aircraft: {e}")
    
    async def create_events_from_aircraft(self, aircraft_list: List[Dict[str, Any]]):
        """إنشاء أحداث من الطائرات العسكرية"""
        if not aircraft_list:
            return
        
        try:
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            for ac in aircraft_list:
                # التحقق من عدم وجود حدث مشابه خلال الساعة الماضية
                existing = await conn.fetchval("""
                    SELECT COUNT(*) FROM events 
                    WHERE event_type = 'air_activity' 
                    AND occurred_at > NOW() - INTERVAL '1 hour'
                    AND ST_DWithin(
                        ST_SetSRID(ST_MakePoint(lng, lat), 4326)::geography,
                        ST_SetSRID(ST_MakePoint($1, $2), 4326)::geography,
                        50000
                    )
                """, ac['lng'], ac['lat'])
                
                if existing == 0:
                    # إنشاء حدث جديد
                    severity = 'critical' if ac.get('model', '').upper() in ['SU-35', 'F-35', 'F-22'] else 'warning'
                    
                    await conn.execute("""
                        INSERT INTO events (title, description, event_type, severity, 
                                           lat, lng, location_name, country_code, 
                                           occurred_at, status, confidence_score)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'confirmed', 0.85)
                    """,
                        f"تحرك طائرة عسكرية {ac['model']}",
                        f"رصد طائرة {ac['model']} برقم تعريف {ac['identifier']} "
                        f"على ارتفاع {ac['altitude']} قدم، بسرعة {ac['speed']} عقدة",
                        'air_activity',
                        severity,
                        ac['lat'],
                        ac['lng'],
                        f"خط الطول {ac['lat']:.2f} / خط العرض {ac['lng']:.2f}",
                        ac['country'],
                        ac['timestamp']
                    )
                    
                    logger.info(f"✅ Created event for military aircraft: {ac['identifier']}")
            
            await conn.close()
            
        except Exception as e:
            logger.error(f"Error creating events: {e}")
    
    async def run(self):
        """تشغيل التتبع المستمر"""
        logger.info("🛫 Starting ADS-B Tracker...")
        
        while True:
            try:
                aircraft = await self.fetch_aircraft()
                if aircraft:
                    await self.save_to_database(aircraft)
                    await self.create_events_from_aircraft(aircraft)
                    logger.info(f"📡 Found {len(aircraft)} military aircraft")
                else:
                    logger.debug("No military aircraft found")
                
            except Exception as e:
                logger.error(f"Error in ADS-B tracker loop: {e}")
            
            await asyncio.sleep(15)  # تحديث كل 15 ثانية


# Singleton instance
adsb_tracker = ADSBTracker()
