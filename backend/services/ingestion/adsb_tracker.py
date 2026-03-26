"""
ADS-B Aircraft Tracker
رصد الطائرات العسكرية
"""

import asyncio
import asyncpg
import os
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ADSBTracker:
    def __init__(self):
        self.military_aircraft = [
            {'id': '1', 'model': 'F-16', 'lat': 36.2, 'lng': 37.1, 'country': 'SY', 'altitude': 25000},
            {'id': '2', 'model': 'SU-35', 'lat': 35.8, 'lng': 36.5, 'country': 'RU', 'altitude': 32000},
            {'id': '3', 'model': 'F-35', 'lat': 34.5, 'lng': 35.0, 'country': 'IL', 'altitude': 28000}
        ]
    
    async def fetch_aircraft(self):
        """جلب بيانات الطائرات"""
        return self.military_aircraft
    
    async def save_to_db(self, aircraft_data):
        """حفظ بيانات الطائرات"""
        try:
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            for aircraft in aircraft_data:
                await conn.execute("""
                    INSERT INTO military_assets (asset_type, identifier, model, current_location, 
                                                 altitude_meters, speed_knots, country_code, last_seen, is_active)
                    VALUES ($1, $2, $3, ST_SetSRID(ST_MakePoint($4, $5), 4326)::geography, 
                           $6, $7, $8, $9, true)
                    ON CONFLICT (identifier) DO UPDATE SET
                        current_location = EXCLUDED.current_location,
                        last_seen = EXCLUDED.last_seen,
                        is_active = true
                """, 
                    'aircraft',
                    aircraft['id'],
                    aircraft['model'],
                    aircraft['lng'],
                    aircraft['lat'],
                    aircraft.get('altitude', 0),
                    400,
                    aircraft['country'],
                    datetime.now()
                )
            
            await conn.close()
            logger.info(f"✅ تم حفظ {len(aircraft_data)} طائرة في قاعدة البيانات")
            
        except Exception as e:
            logger.error(f"❌ خطأ في حفظ البيانات: {e}")
    
    async def run(self):
        """تشغيل التتبع"""
        logger.info("🛫 بدء تشغيل نظام تتبع الطائرات...")
        while True:
            try:
                aircraft = await self.fetch_aircraft()
                if aircraft:
                    await self.save_to_db(aircraft)
            except Exception as e:
                logger.error(f"خطأ: {e}")
            
            await asyncio.sleep(60)  # تحديث كل دقيقة


if __name__ == "__main__":
    tracker = ADSBTracker()
    asyncio.run(tracker.run())
