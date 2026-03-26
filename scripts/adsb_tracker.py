#!/usr/bin/env python3
import asyncio
import asyncpg
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting ADS-B Tracker...")
    
    while True:
        try:
            conn = await asyncpg.connect(
                host="postgres",
                port=5432,
                user="conflict_user",
                password="conflict_pass_2024",
                database="conflictradar"
            )
            
            # بيانات الطائرات التجريبية
            aircraft_list = [
                {"type": "aircraft", "id": "F-16-001", "model": "F-16", "lng": 37.1, "lat": 36.2, "country": "SY"},
                {"type": "aircraft", "id": "SU-35-002", "model": "SU-35", "lng": 36.5, "lat": 35.8, "country": "RU"},
                {"type": "aircraft", "id": "F-35-003", "model": "F-35", "lng": 35.0, "lat": 34.5, "country": "IL"},
                {"type": "aircraft", "id": "MQ-9-004", "model": "MQ-9 Reaper", "lng": 37.5, "lat": 36.0, "country": "US"},
                {"type": "aircraft", "id": "TU-22-005", "model": "TU-22M", "lng": 38.0, "lat": 35.5, "country": "RU"}
            ]
            
            for ac in aircraft_list:
                await conn.execute("""
                    INSERT INTO military_assets (asset_type, identifier, model, current_location, country_code, last_seen, is_active)
                    VALUES ($1, $2, $3, ST_SetSRID(ST_MakePoint($4, $5), 4326)::geography, $6, NOW(), true)
                    ON CONFLICT (identifier) DO UPDATE SET
                        current_location = EXCLUDED.current_location,
                        last_seen = EXCLUDED.last_seen,
                        is_active = true
                """, ac["type"], ac["id"], ac["model"], ac["lng"], ac["lat"], ac["country"])
            
            await conn.close()
            logger.info(f"Updated {len(aircraft_list)} aircraft")
            
        except Exception as e:
            logger.error(f"Error: {e}")
        
        await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(main())
