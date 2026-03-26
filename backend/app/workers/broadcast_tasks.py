"""
Broadcast Tasks
بث الأحداث الجديدة عبر WebSocket
"""

import asyncio
import logging
from celery import shared_task
from datetime import datetime
import asyncpg
import os
import json
import redis.asyncio as redis

logger = logging.getLogger(__name__)


async def get_db_connection():
    return await asyncpg.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=int(os.getenv('POSTGRES_PORT', 5432)),
        user=os.getenv('POSTGRES_USER', 'conflict_user'),
        password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
        database=os.getenv('POSTGRES_DB', 'conflictradar')
    )


@shared_task(name='app.workers.broadcast_tasks.broadcast_new_event')
def broadcast_new_event(event_id: str):
    """
    بث حدث جديد لجميع المستخدمين المتصلين
    """
    logger.info(f"📡 Broadcasting event {event_id}...")
    
    async def _broadcast():
        conn = await get_db_connection()
        
        # Get event details
        event = await conn.fetchrow("""
            SELECT id, title, description, event_type, severity, lat, lng, location_name, occurred_at
            FROM events
            WHERE id = $1
        """, event_id)
        
        if event:
            message = {
                'type': 'new_event',
                'data': {
                    'id': str(event['id']),
                    'title': event['title'],
                    'description': event['description'],
                    'event_type': event['event_type'],
                    'severity': event['severity'],
                    'lat': float(event['lat']) if event['lat'] else None,
                    'lng': float(event['lng']) if event['lng'] else None,
                    'location_name': event['location_name'],
                    'occurred_at': event['occurred_at'].isoformat()
                },
                'timestamp': datetime.now().isoformat()
            }
            
            # Publish to Redis pub/sub
            redis_client = redis.Redis(
                host=os.getenv('REDIS_HOST', 'redis'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                password=os.getenv('REDIS_PASSWORD', ''),
                decode_responses=True
            )
            await redis_client.publish('events', json.dumps(message))
            await redis_client.close()
            
            logger.info(f"✅ Broadcasted event {event_id}")
        
        await conn.close()
        return {'status': 'success', 'event_id': event_id}
    
    return asyncio.run(_broadcast())
