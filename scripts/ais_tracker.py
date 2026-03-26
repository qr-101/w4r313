#!/usr/bin/env python3
import asyncio
import asyncpg
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting AIS Tracker...")
    
    while True:
        try:
            conn = await asyncpg.connect(
                host="postgres",
                port=5432,
                user="conflict_user",
                password="conflict_pass_2024",
                database="conflictradar"
            )
            
            # بيانات السفن التجريبية
            vessels_list = [
                {"type": "naval_vessel", "id": "USS Arleigh Burke", "model": "Destroyer", "lng": 35.0, "lat": 35.5, "country": "US"},
                {"type": "naval_vessel", "id": "FS Charles de Gaulle", "model": "Aircraft Carrier", "lng": 33.2, "lat": 34.8, "country": "FR"},
                {"type": "naval_vessel", "id": "HMS Queen Elizabeth", "model": "Aircraft Carrier", "lng": 34.5, "lat": 35.2, "country": "UK"},
                {"type": "naval_vessel", "id": "INS Vikramaditya", "model": "Aircraft Carrier", "lng": 32.5, "lat": 34.0, "country": "IN"},
                {"type": "naval_vessel", "id": "PLA Navy Type 055", "model": "Destroyer", "lng": 33.5, "lat": 34.5, "country": "CN"}
            ]
            
            for v in vessels_list:
                await conn.execute("""
                    INSERT INTO military_assets (asset_type, identifier, model, current_location, country_code, last_seen, is_active)
                    VALUES ($1, $2, $3, ST_SetSRID(ST_MakePoint($4, $5), 4326)::geography, $6, NOW(), true)
                    ON CONFLICT (identifier) DO UPDATE SET
                        current_location = EXCLUDED.current_location,
                        last_seen = EXCLUDED.last_seen,
                        is_active = true
                """, v["type"], v["id"], v["model"], v["lng"], v["lat"], v["country"])
            
            await conn.close()
            logger.info(f"Updated {len(vessels_list)} vessels")
            
        except Exception as e:
            logger.error(f"Error: {e}")
        
        await asyncio.sleep(120)

if __name__ == "__main__":
    asyncio.run(main())
