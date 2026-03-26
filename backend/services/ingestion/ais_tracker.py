"""
AIS Naval Vessel Tracker
رصد السفن الحربية
"""

import asyncio
import asyncpg
import os
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AISTracker:
    def __init__(self):
        self.naval_vessels = [
            {'id': '1', 'name': 'USS Arleigh Burke', 'lat': 35.5, 'lng': 35.0, 'country': 'US', 'type': 'Destroyer'},
            {'id': '2', 'name': 'FS Charles de Gaulle', 'lat': 34.8, 'lng': 33.2, 'country': 'FR', 'type': 'Aircraft Carrier'},
            {'id': '3', 'name': 'HMS Queen Elizabeth', 'lat': 35.2, 'lng': 34.5, 'country': 'UK', 'type': 'Aircraft Carrier'}
        ]
    
    async def fetch_vessels(self):
        """جلب بيانات السفن"""
        return self.naval_vessels
    
    async def save_to_db(self, vessels):
        """حفظ بيانات السفن"""
        try:
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            for vessel in vessels:
                await conn.execute("""
                    INSERT INTO military_assets (asset_type, identifier, model, current_location,
                                                 speed_knots, country_code, last_seen, is_active)
                    VALUES ($1, $2, $3, ST_SetSRID(ST_MakePoint($4, $5), 4326)::geography,
                           $6, $7, $8, true)
                    ON CONFLICT (identifier) DO UPDATE SET
                        current_location = EXCLUDED.current_location,
                        last_seen = EXCLUDED.last_seen,
                        is_active = true
                """,
                    'naval_vessel',
                    vessel['name'],
                    vessel['type'],
                    vessel['lng'],
                    vessel['lat'],
                    15,
                    vessel['country'],
                    datetime.now()
                )
            
            await conn.close()
            logger.info(f"✅ تم حفظ {len(vessels)} سفينة في قاعدة البيانات")
            
        except Exception as e:
            logger.error(f"❌ خطأ في حفظ البيانات: {e}")
    
    async def run(self):
        """تشغيل التتبع"""
        logger.info("🚢 بدء تشغيل نظام تتبع السفن...")
        while True:
            try:
                vessels = await self.fetch_vessels()
                if vessels:
                    await self.save_to_db(vessels)
            except Exception as e:
                logger.error(f"خطأ: {e}")
            
            await asyncio.sleep(120)  # تحديث كل دقيقتين


if __name__ == "__main__":
    tracker = AISTracker()
    asyncio.run(tracker.run())
