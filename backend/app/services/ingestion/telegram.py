"""
Telegram Message Scraper
جلب الأخبار العاجلة من قنوات تلغرام
"""

import asyncio
import logging
import asyncpg
import os
from datetime import datetime
from typing import List, Dict, Any
import re

logger = logging.getLogger(__name__)


class TelegramScraper:
    """جمع الأخبار من قنوات تلغرام"""
    
    # قنوات الرصد الجيوسياسي
    TELEGRAM_CHANNELS = [
        'syriancivilwar',
        'military_osint',
        'conflict_news',
        'breaking_news_ar',
        'southfront',
        'liveuamap_ar',
        'middle_east_eye',
    ]
    
    # كلمات مفتاحية للفلترة
    KEYWORDS = [
        'غارة', 'قصف', 'استهداف', 'تحليق', 'اشتباك', 'معارك',
        'عاجل', 'طارئ', 'تصعيد', 'توتر', 'حدود', 'عسكري',
        'طائرة', 'مسيرة', 'صواريخ', 'انفجار', 'ميداني'
    ]
    
    def __init__(self, api_id: str = None, api_hash: str = None):
        self.api_id = api_id or os.getenv('TELEGRAM_API_ID')
        self.api_hash = api_hash or os.getenv('TELEGRAM_API_HASH')
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        
        # محاكاة البيانات (للتجربة)
        self.simulated_messages = [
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
            },
            {
                'channel': 'conflict_news',
                'text': 'اشتباكات عنيفة على الحدود السورية التركية',
                'date': datetime.now(),
                'link': 'https://t.me/conflict_news/111'
            },
            {
                'channel': 'breaking_news_ar',
                'text': 'تصريح عاجل من وزارة الدفاع السورية',
                'date': datetime.now(),
                'link': 'https://t.me/breaking_news_ar/222'
            }
        ]
    
    def is_relevant(self, text: str) -> bool:
        """التحقق من أهمية الخبر"""
        text_lower = text.lower()
        return any(kw in text_lower for kw in self.KEYWORDS)
    
    def extract_location(self, text: str) -> Dict[str, str]:
        """استخراج الموقع من النص"""
        locations = {
            'إدلب': 'Idlib',
            'حلب': 'Aleppo',
            'دمشق': 'Damascus',
            'حمص': 'Homs',
            'الرقة': 'Raqqa',
            'دير الزور': 'Deir ez-Zor',
            'القامشلي': 'Qamishli',
            'الحدود': 'Border',
        }
        
        for ar, en in locations.items():
            if ar in text:
                return {'ar': ar, 'en': en}
        
        return {'ar': 'غير محدد', 'en': 'Unknown'}
    
    def determine_event_type(self, text: str) -> str:
        """تحديد نوع الحدث"""
        text_lower = text.lower()
        
        if any(kw in text_lower for kw in ['غارة', 'قصف', 'استهداف']):
            return 'military_strike'
        elif any(kw in text_lower for kw in ['تحليق', 'طائرة', 'مسيرة']):
            return 'air_activity'
        elif any(kw in text_lower for kw in ['اشتباك', 'معارك']):
            return 'ground_combat'
        elif any(kw in text_lower for kw in ['انفجار', 'تفجير']):
            return 'explosion'
        elif any(kw in text_lower for kw in ['تصريح', 'بيان']):
            return 'political_statement'
        elif any(kw in text_lower for kw in ['حدود', 'معبر']):
            return 'border_incident'
        
        return 'other'
    
    def determine_severity(self, text: str) -> str:
        """تحديد شدة الحدث"""
        text_lower = text.lower()
        
        if any(kw in text_lower for kw in ['عاجل', 'كارثة', 'قتلى', 'شهداء', 'مجزرة']):
            return 'critical'
        elif any(kw in text_lower for kw in ['تحذير', 'تهديد', 'تصعيد']):
            return 'warning'
        
        return 'info'
    
    async def fetch_messages(self) -> List[Dict[str, Any]]:
        """
        جلب الرسائل من تلغرام
        (محاكاة للتجربة - سيتم ربط Telethon لاحقاً)
        """
        try:
            # محاكاة البيانات (للتجربة)
            messages = []
            
            for msg in self.simulated_messages:
                if self.is_relevant(msg['text']):
                    location = self.extract_location(msg['text'])
                    event_type = self.determine_event_type(msg['text'])
                    severity = self.determine_severity(msg['text'])
                    
                    messages.append({
                        'id': f"tg_{msg['channel']}_{int(msg['date'].timestamp())}",
                        'source': 'telegram',
                        'channel': msg['channel'],
                        'text': msg['text'],
                        'location': location,
                        'event_type': event_type,
                        'severity': severity,
                        'timestamp': msg['date'],
                        'url': msg['link']
                    })
            
            return messages
            
        except Exception as e:
            logger.error(f"Error fetching Telegram messages: {e}")
            return []
    
    async def save_to_database(self, messages: List[Dict[str, Any]]):
        """حفظ الرسائل في قاعدة البيانات"""
        if not messages:
            return
        
        try:
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            for msg in messages:
                # التحقق من عدم التكرار
                existing = await conn.fetchval("""
                    SELECT COUNT(*) FROM events 
                    WHERE title = $1 
                    AND occurred_at > NOW() - INTERVAL '1 hour'
                """, msg['text'][:100])
                
                if existing == 0:
                    # تحديد إحداثيات تقريبية للموقع
                    lat, lng = await self.get_coordinates(msg['location']['ar'])
                    
                    await conn.execute("""
                        INSERT INTO events (title, description, event_type, severity, 
                                           lat, lng, location_name, country_code, 
                                           occurred_at, status, confidence_score, entities)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'raw', 0.6, $10)
                    """,
                        msg['text'][:200],
                        f"المصدر: تلغرام ({msg['channel']})\n{msg['text']}",
                        msg['event_type'],
                        msg['severity'],
                        lat,
                        lng,
                        msg['location']['ar'],
                        self.get_country_code(msg['location']['ar']),
                        msg['timestamp'],
                        {'source': 'telegram', 'channel': msg['channel'], 'url': msg['url']}
                    )
                    
                    logger.info(f"✅ Saved Telegram message from {msg['channel']}")
            
            await conn.close()
            
        except Exception as e:
            logger.error(f"Error saving Telegram messages: {e}")
    
    async def get_coordinates(self, location_name: str) -> tuple:
        """الحصول على إحداثيات الموقع"""
        # إحداثيات تقريبية للمدن السورية
        coordinates = {
            'إدلب': (35.93, 36.63),
            'حلب': (36.20, 37.16),
            'دمشق': (33.51, 36.29),
            'حمص': (34.73, 36.71),
            'الرقة': (35.95, 39.01),
            'دير الزور': (35.34, 40.15),
            'القامشلي': (37.05, 41.21),
            'الحدود': (36.00, 38.00),
        }
        
        for name, coords in coordinates.items():
            if name in location_name:
                return coords
        
        return (35.00, 38.00)  # وسط سوريا
    
    def get_country_code(self, location_name: str) -> str:
        """الحصول على رمز الدولة"""
        if 'سوريا' in location_name or any(city in location_name for city in ['إدلب', 'حلب', 'دمشق', 'حمص']):
            return 'SY'
        elif 'تركيا' in location_name:
            return 'TR'
        elif 'العراق' in location_name:
            return 'IQ'
        elif 'إيران' in location_name:
            return 'IR'
        elif 'روسيا' in location_name:
            return 'RU'
        
        return 'UN'
    
    async def run(self):
        """تشغيل الجمع المستمر"""
        logger.info("📡 Starting Telegram scraper...")
        
        while True:
            try:
                messages = await self.fetch_messages()
                if messages:
                    await self.save_to_database(messages)
                    logger.info(f"📡 Found {len(messages)} relevant Telegram messages")
                
            except Exception as e:
                logger.error(f"Error in Telegram scraper loop: {e}")
            
            await asyncio.sleep(20)  # تحديث كل 20 ثانية


# Singleton instance
telegram_scraper = TelegramScraper()
