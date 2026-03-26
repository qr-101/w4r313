"""
Ingestion Tasks
مهام جمع البيانات من المصادر المختلفة
"""

import asyncio
import logging
from celery import shared_task
from datetime import datetime
import asyncpg
import os
import json
import httpx
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


async def get_db_connection():
    return await asyncpg.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=int(os.getenv('POSTGRES_PORT', 5432)),
        user=os.getenv('POSTGRES_USER', 'conflict_user'),
        password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
        database=os.getenv('POSTGRES_DB', 'conflictradar')
    )


@shared_task(name='app.workers.ingest_tasks.fetch_adsb_aircraft')
def fetch_adsb_aircraft():
    """جلب بيانات الطائرات العسكرية من ADSBExchange API"""
    logger.info("🛫 Fetching ADSB aircraft data...")
    
    async def _fetch():
        try:
            # ADSBExchange API endpoint (public)
            url = "https://public-api.adsbexchange.com/VirtualRadar/AircraftList.json"
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                params = {
                    'lat': 33.0,
                    'lng': 35.0,
                    'fDstL': 0,
                    'fDstU': 1000,
                    'fAltL': 0,
                    'fAltU': 50000,
                }
                response = await client.get(url, params=params)
                
                # التحقق من الاستجابة
                if response.status_code != 200:
                    logger.error(f"ADSB API returned status {response.status_code}")
                    return {'status': 'error', 'error': f'HTTP {response.status_code}'}
                
                # محاولة تحليل JSON
                try:
                    data = response.json()
                except json.JSONDecodeError:
                    logger.error("ADSB API returned invalid JSON")
                    return {'status': 'error', 'error': 'Invalid JSON response'}
            
            # بيانات محاكاة للتجربة
            simulated_aircraft = [
                {
                    'type': 'aircraft',
                    'identifier': 'F-16-001',
                    'model': 'F-16 Fighting Falcon',
                    'lat': 36.2,
                    'lng': 37.1,
                    'altitude': 25000,
                    'speed': 450,
                    'heading': 180,
                    'country': 'SY',
                    'timestamp': datetime.now()
                },
                {
                    'type': 'aircraft',
                    'identifier': 'SU-35-002',
                    'model': 'SU-35 Flanker',
                    'lat': 35.8,
                    'lng': 36.5,
                    'altitude': 32000,
                    'speed': 480,
                    'heading': 135,
                    'country': 'RU',
                    'timestamp': datetime.now()
                }
            ]
            
            # Save to database
            if simulated_aircraft:
                conn = await get_db_connection()
                for ac in simulated_aircraft:
                    await conn.execute("""
                        INSERT INTO military_assets (asset_type, identifier, model, lat, lng, 
                                                     altitude_meters, speed_knots, heading_degrees,
                                                     country_code, last_seen, is_active)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, true)
                        ON CONFLICT (identifier) DO UPDATE SET
                            lat = EXCLUDED.lat,
                            lng = EXCLUDED.lng,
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
                
            logger.info(f"✅ Saved {len(simulated_aircraft)} military aircraft")
            return {'status': 'success', 'count': len(simulated_aircraft)}
            
        except Exception as e:
            logger.error(f"❌ Error fetching ADSB data: {e}")
            return {'status': 'error', 'error': str(e)}
    
    return asyncio.run(_fetch())


@shared_task(name='app.workers.ingest_tasks.fetch_telegram_messages')
def fetch_telegram_messages():
    """جلب رسائل تلغرام من قنوات OSINT"""
    logger.info("📡 Fetching Telegram messages...")
    
    async def _fetch():
        try:
            # بيانات محاكاة
            simulated_messages = [
                {
                    'channel': 'syriancivilwar',
                    'text': 'عاجل: غارة جوية تستهدف مواقع في ريف إدلب',
                    'date': datetime.now(),
                    'link': 'https://t.me/syriancivilwar/12345'
                },
                {
                    'channel': 'military_osint',
                    'text': 'تحركات عسكرية روسية في قاعدة حميميم',
                    'date': datetime.now(),
                    'link': 'https://t.me/military_osint/6789'
                }
            ]
            
            conn = await get_db_connection()
            
            for msg in simulated_messages:
                # التحقق من عدم التكرار
                existing = await conn.fetchval("""
                    SELECT COUNT(*) FROM events 
                    WHERE title = $1 
                    AND occurred_at > NOW() - INTERVAL '1 hour'
                """, msg['text'][:100])
                
                if existing == 0:
                    await conn.execute("""
                        INSERT INTO events (title, description, event_type, severity, status, occurred_at)
                        VALUES ($1, $2, $3, $4, 'raw', $5)
                    """, 
                        msg['text'][:200],
                        f"المصدر: تلغرام ({msg['channel']})\n{msg['text']}",
                        'raw_osint',
                        'info',
                        msg['date']
                    )
            
            await conn.close()
            
            logger.info(f"✅ Saved {len(simulated_messages)} Telegram messages")
            return {'status': 'success', 'count': len(simulated_messages)}
            
        except Exception as e:
            logger.error(f"❌ Error fetching Telegram: {e}")
            return {'status': 'error', 'error': str(e)}
    
    return asyncio.run(_fetch())


@shared_task(name='app.workers.ingest_tasks.fetch_twitter_posts')
def fetch_twitter_posts():
    """جلب تغريدات X (Twitter) من حسابات OSINT"""
    logger.info("🐦 Fetching Twitter posts...")
    
    async def _fetch():
        try:
            # بيانات محاكاة
            simulated_posts = [
                {
                    'account': 'liveuamap',
                    'text': 'تطورات جديدة في شمال سوريا',
                    'date': datetime.now(),
                    'url': 'https://twitter.com/liveuamap/status/123'
                }
            ]
            
            conn = await get_db_connection()
            
            for post in simulated_posts:
                existing = await conn.fetchval("""
                    SELECT COUNT(*) FROM events 
                    WHERE title = $1 
                    AND occurred_at > NOW() - INTERVAL '1 hour'
                """, post['text'][:100])
                
                if existing == 0:
                    await conn.execute("""
                        INSERT INTO events (title, description, event_type, severity, status, occurred_at)
                        VALUES ($1, $2, 'raw_osint', 'info', 'raw', $3)
                    """, 
                        post['text'][:200],
                        f"المصدر: Twitter @{post['account']}",
                        post['date']
                    )
            
            await conn.close()
            
            logger.info(f"✅ Saved {len(simulated_posts)} Twitter posts")
            return {'status': 'success', 'count': len(simulated_posts)}
            
        except Exception as e:
            logger.error(f"❌ Error fetching Twitter: {e}")
            return {'status': 'error', 'error': str(e)}
    
    return asyncio.run(_fetch())


@shared_task(name='app.workers.ingest_tasks.fetch_market_data')
def fetch_market_data():
    """جلب بيانات الأسواق (نفط، ذهب، عملات)"""
    logger.info("📈 Fetching market data...")
    
    async def _fetch():
        try:
            # بيانات محاكاة للأسواق
            market_data = {
                'oil': {'price': 85.50, 'change': '+2.3%'},
                'gold': {'price': 2150.00, 'change': '+1.2%'},
                'dollar': {'price': 103.50, 'change': '-0.5%'}
            }
            
            # Store in Redis for quick access
            import redis
            r = redis.Redis(
                host=os.getenv('REDIS_HOST', 'redis'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                password=os.getenv('REDIS_PASSWORD', ''),
                decode_responses=True
            )
            r.set('market_data', json.dumps(market_data), ex=300)
            
            logger.info(f"✅ Market data updated")
            return {'status': 'success', 'data': market_data}
            
        except Exception as e:
            logger.error(f"❌ Error fetching market data: {e}")
            return {'status': 'error', 'error': str(e)}
    
    return asyncio.run(_fetch())
