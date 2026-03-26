"""
AI Event Summarizer
تلخيص الأحداث
"""

import asyncio
import asyncpg
import os
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EventSummarizer:
    
    def summarize_basic(self, event_data):
        """تلخيص بسيط"""
        title = event_data.get('title', '')
        description = event_data.get('description', '')
        
        if description and len(description) > 100:
            summary = description[:100] + "..."
        elif description:
            summary = description
        else:
            summary = title
        
        return {
            'summary': summary,
            'key_points': [title[:50]],
            'sentiment': 'neutral',
            'confidence': 0.7
        }
    
    async def process_recent_events(self):
        """معالجة الأحداث الحديثة"""
        try:
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            # جلب الأحداث التي ليس لها تلخيص
            events = await conn.fetch("""
                SELECT id, title, description, event_type 
                FROM events 
                WHERE ai_summary IS NULL 
                AND occurred_at > NOW() - INTERVAL '30 days'
                LIMIT 20
            """)
            
            logger.info(f"📝 جاري معالجة {len(events)} حدث...")
            
            for event in events:
                summary_data = self.summarize_basic(dict(event))
                
                await conn.execute("""
                    UPDATE events 
                    SET ai_summary = $1
                    WHERE id = $2
                """, 
                    summary_data['summary'],
                    event['id']
                )
                
                logger.info(f"✅ تم تلخيص الحدث: {event['title'][:50]}...")
            
            await conn.close()
            logger.info("🎯 اكتمل تلخيص الأحداث!")
            
        except Exception as e:
            logger.error(f"❌ خطأ: {e}")


if __name__ == "__main__":
    summarizer = EventSummarizer()
    asyncio.run(summarizer.process_recent_events())
