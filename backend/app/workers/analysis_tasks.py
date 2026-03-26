"""
Analysis Tasks
معالجة وتحليل البيانات باستخدام NLP والذكاء الاصطناعي
"""

import asyncio
import logging
from celery import shared_task
from datetime import datetime
import asyncpg
import os
import json
import re
from typing import Dict, Any, List, Tuple

logger = logging.getLogger(__name__)


async def get_db_connection():
    return await asyncpg.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=int(os.getenv('POSTGRES_PORT', 5432)),
        user=os.getenv('POSTGRES_USER', 'conflict_user'),
        password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
        database=os.getenv('POSTGRES_DB', 'conflictradar')
    )


def extract_entities(text: str) -> Dict[str, List[str]]:
    """
    استخراج الكيانات من النص (NER - Named Entity Recognition)
    """
    entities = {
        'locations': [],
        'organizations': [],
        'people': [],
        'dates': [],
        'keywords': []
    }
    
    # Simple keyword extraction (SpaCy will be added later)
    location_keywords = ['سوريا', 'إدلب', 'دمشق', 'حلب', 'حمص', 'العراق', 'إيران', 'تركيا', 'روسيا', 'أمريكا']
    org_keywords = ['الجيش', 'الدفاع', 'وزارة', 'الأمم المتحدة', 'الناتو', 'حزب الله']
    person_keywords = ['الرئيس', 'وزير', 'قائد', 'الأسد', 'بوتين', 'ترامب']
    
    text_lower = text.lower()
    
    for loc in location_keywords:
        if loc in text_lower:
            entities['locations'].append(loc)
    
    for org in org_keywords:
        if org in text_lower:
            entities['organizations'].append(org)
    
    for person in person_keywords:
        if person in text_lower:
            entities['people'].append(person)
    
    # Simple date extraction
    date_patterns = [
        r'\d{1,2}/\d{1,2}/\d{4}',
        r'\d{1,2}-\d{1,2}-\d{4}',
        r'اليوم',
        r'أمس',
        r'غداً'
    ]
    for pattern in date_patterns:
        matches = re.findall(pattern, text)
        entities['dates'].extend(matches)
    
    return entities


def extract_event_type(text: str) -> str:
    """
    تحديد نوع الحدث بناءً على الكلمات المفتاحية
    """
    text_lower = text.lower()
    
    event_types = {
        'military_strike': ['غارة', 'قصف', 'استهداف', 'ضربة', 'قصف جوي'],
        'air_activity': ['تحليق', 'طيران', 'طائرة', 'مروحية', 'طائرة مسيرة'],
        'naval_movement': ['بحرية', 'سفينة', 'أسطول', 'زورق'],
        'ground_combat': ['اشتباك', 'معارك', 'قصف مدفعي', 'هجوم بري'],
        'explosion': ['انفجار', 'تفجير', 'دوي'],
        'political_statement': ['تصريح', 'بيان', 'وزارة', 'خارجية'],
        'diplomatic_incident': ['سفير', 'دبلوماسي', 'استدعاء'],
        'border_incident': ['حدود', 'معبر', 'عبور غير شرعي'],
        'military_exercise': ['مناورات', 'تدريبات عسكرية'],
        'cyber_attack': ['هجوم سيبراني', 'اختراق', 'قرصنة']
    }
    
    for event_type, keywords in event_types.items():
        for keyword in keywords:
            if keyword in text_lower:
                return event_type
    
    return 'other'


def calculate_severity(text: str, event_type: str) -> str:
    """
    حساب شدة الحدث بناءً على الكلمات المفتاحية
    """
    text_lower = text.lower()
    
    critical_keywords = ['عاجل', 'طارئ', 'كارثة', 'قتلى', 'شهداء', 'مجزرة', 'حرب']
    warning_keywords = ['تحذير', 'تهديد', 'تصعيد', 'توتر', 'غضب']
    
    for keyword in critical_keywords:
        if keyword in text_lower:
            return 'critical'
    
    for keyword in warning_keywords:
        if keyword in text_lower:
            return 'warning'
    
    if event_type in ['military_strike', 'ground_combat', 'explosion']:
        return 'warning'
    
    return 'info'


def calculate_confidence(text: str) -> float:
    """
    حساب درجة الثقة في الحدث
    """
    text_lower = text.lower()
    confidence = 0.5
    
    # Increase confidence with specific indicators
    if 'مصدر' in text_lower and 'رسمي' in text_lower:
        confidence += 0.3
    if 'تأكيد' in text_lower or 'أكد' in text_lower:
        confidence += 0.2
    if 'عاجل' in text_lower:
        confidence += 0.1
    
    # Decrease confidence with uncertainty indicators
    if 'ربما' in text_lower or 'قد' in text_lower or 'شائعات' in text_lower:
        confidence -= 0.2
    if 'غير مؤكد' in text_lower:
        confidence -= 0.3
    
    return min(max(confidence, 0.0), 1.0)


def calculate_tension_score(event_type: str, severity: str) -> int:
    """
    حساب نقاط التوتر للحدث
    """
    base_scores = {
        'military_strike': 5,
        'air_activity': 3,
        'naval_movement': 4,
        'ground_combat': 5,
        'explosion': 4,
        'political_statement': 1,
        'diplomatic_incident': 2,
        'border_incident': 3,
        'military_exercise': 2,
        'cyber_attack': 3,
        'other': 1
    }
    
    severity_multipliers = {
        'info': 1,
        'warning': 2,
        'critical': 3,
        'emergency': 4
    }
    
    base = base_scores.get(event_type, 1)
    multiplier = severity_multipliers.get(severity, 1)
    
    return base * multiplier


@shared_task(name='app.workers.analysis_tasks.process_unanalyzed_events')
def process_unanalyzed_events():
    """
    معالجة الأحداث غير المحللة باستخدام NLP
    """
    logger.info("🧠 Processing unanalyzed events...")
    
    async def _process():
        conn = await get_db_connection()
        
        # Get unanalyzed events
        events = await conn.fetch("""
            SELECT id, title, description, event_type
            FROM events
            WHERE ai_summary IS NULL
            LIMIT 50
        """)
        
        processed = 0
        for event in events:
            text = f"{event['title']} {event['description'] or ''}"
            
            # Extract entities
            entities = extract_entities(text)
            
            # Determine event type
            detected_type = extract_event_type(text)
            final_type = detected_type if event['event_type'] == 'raw_osint' else event['event_type']
            
            # Calculate severity
            severity = calculate_severity(text, final_type)
            
            # Calculate confidence
            confidence = calculate_confidence(text)
            
            # Calculate tension score
            tension_score = calculate_tension_score(final_type, severity)
            
            # Generate AI summary
            summary = f"{event['title'][:100]}..."
            
            # Update event
            await conn.execute("""
                UPDATE events
                SET 
                    event_type = $2,
                    severity = $3,
                    confidence_score = $4,
                    ai_summary = $5,
                    entities = $6
                WHERE id = $1
            """, event['id'], final_type, severity, confidence, summary, json.dumps(entities))
            
            processed += 1
            
            logger.info(f"✅ Processed event {event['id']}: {final_type} (confidence: {confidence})")
        
        await conn.close()
        
        logger.info(f"✅ Processed {processed} events")
        return {'status': 'success', 'processed': processed}
    
    return asyncio.run(_process())


@shared_task(name='app.workers.analysis_tasks.update_global_tension_index')
def update_global_tension_index():
    """
    تحديث مؤشر التوتر العالمي
    """
    logger.info("📊 Updating global tension index...")
    
    async def _update():
        conn = await get_db_connection()
        
        # Get events from last 24 hours
        events = await conn.fetch("""
            SELECT event_type, severity, confidence_score
            FROM events
            WHERE occurred_at > NOW() - INTERVAL '24 hours'
            AND status = 'confirmed'
        """)
        
        total_tension = 0
        total_confidence = 0
        
        for event in events:
            tension = calculate_tension_score(event['event_type'], event['severity'])
            confidence = event['confidence_score'] or 0.5
            total_tension += tension * confidence
            total_confidence += confidence
        
        if total_confidence > 0:
            tension_index = (total_tension / total_confidence) * 10
        else:
            tension_index = 0
        
        # Store in Redis
        import redis
        r = redis.Redis(
            host=os.getenv('REDIS_HOST', 'redis'),
            port=int(os.getenv('REDIS_PORT', 6379)),
            password=os.getenv('REDIS_PASSWORD', ''),
            decode_responses=True
        )
        r.set('global_tension_index', json.dumps({
            'index': round(tension_index, 2),
            'timestamp': datetime.now().isoformat(),
            'event_count': len(events)
        }), ex=300)  # 5 minutes expiry
        
        await conn.close()
        
        logger.info(f"✅ Tension index updated: {tension_index:.2f}")
        return {'status': 'success', 'tension_index': round(tension_index, 2)}
    
    return asyncio.run(_update())
