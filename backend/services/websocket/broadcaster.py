"""
WebSocket Event Broadcaster
بث الأحداث المباشرة
"""

import asyncio
import asyncpg
import os
from datetime import datetime
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EventBroadcaster:
    def __init__(self):
        self.last_event_id = None
    
    async def monitor_new_events(self):
        """مراقبة الأحداث الجديدة"""
        try:
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            logger.info("📡 بدء مراقبة الأحداث الجديدة...")
            
            while True:
                try:
                    # جلب الأحداث الجديدة
                    events = await conn.fetch("""
                        SELECT id, title, description, event_type, severity,
                               lat, lng, location_name, country_code, occurred_at
                        FROM events 
                        WHERE created_at > NOW() - INTERVAL '10 seconds'
                        ORDER BY created_at DESC
                    """)
                    
                    for event in events:
                        event_data = {
                            'type': 'new_event',
                            'data': {
                                'id': str(event['id']),
                                'title': event['title'],
                                'description': event['description'],
                                'event_type': event['event_type'],
                                'severity': event['severity'],
                                'lat': event['lat'],
                                'lng': event['lng'],
                                'location_name': event['location_name'],
                                'country_code': event['country_code'],
                                'occurred_at': event['occurred_at'].isoformat()
                            },
                            'timestamp': datetime.now().isoformat()
                        }
                        
                        logger.info(f"📢 بث حدث جديد: {event['title'][:50]}...")
                        
                        # هنا يمكن إرسال البث عبر WebSocket
                        # (سيتم التكامل مع main.py لاحقاً)
                        
                except Exception as e:
                    logger.error(f"خطأ في المراقبة: {e}")
                
                await asyncio.sleep(5)  # التحقق كل 5 ثواني
            
        except Exception as e:
            logger.error(f"❌ خطأ في الاتصال بقاعدة البيانات: {e}")
        finally:
            await conn.close()


if __name__ == "__main__":
    broadcaster = EventBroadcaster()
    asyncio.run(broadcaster.monitor_new_events())
