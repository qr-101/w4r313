"""
Advanced NLP Entity Extractor
استخراج الكيانات من النصوص العربية
"""

import re
import logging
from typing import List, Dict, Any, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class EntityExtractor:
    """استخراج الكيانات من النصوص العربية"""
    
    def __init__(self):
        # قوائم الكلمات المفتاحية
        self.countries = {
            'سوريا': 'SY', 'سورية': 'SY',
            'العراق': 'IQ',
            'إيران': 'IR',
            'تركيا': 'TR',
            'روسيا': 'RU',
            'أمريكا': 'US', 'الولايات المتحدة': 'US',
            'إسرائيل': 'IL',
            'فرنسا': 'FR',
            'بريطانيا': 'UK',
            'ألمانيا': 'DE',
            'الصين': 'CN',
        }
        
        self.cities = {
            'دمشق': {'lat': 33.5138, 'lng': 36.2765, 'country': 'SY'},
            'حلب': {'lat': 36.2028, 'lng': 37.1340, 'country': 'SY'},
            'إدلب': {'lat': 35.9314, 'lng': 36.6331, 'country': 'SY'},
            'حمص': {'lat': 34.7322, 'lng': 36.7153, 'country': 'SY'},
            'الرقة': {'lat': 35.9500, 'lng': 39.0100, 'country': 'SY'},
            'دير الزور': {'lat': 35.3400, 'lng': 40.1500, 'country': 'SY'},
            'بغداد': {'lat': 33.3152, 'lng': 44.3661, 'country': 'IQ'},
            'الموصل': {'lat': 36.3400, 'lng': 43.1300, 'country': 'IQ'},
            'طهران': {'lat': 35.6892, 'lng': 51.3890, 'country': 'IR'},
            'أنقرة': {'lat': 39.9334, 'lng': 32.8597, 'country': 'TR'},
            'موسكو': {'lat': 55.7558, 'lng': 37.6173, 'country': 'RU'},
            'واشنطن': {'lat': 38.9072, 'lng': -77.0369, 'country': 'US'},
        }
        
        self.organizations = {
            'الجيش السوري': 'Syrian Army',
            'قوات سوريا الديمقراطية': 'SDF',
            'هيئة تحرير الشام': 'HTS',
            'داعش': 'ISIS',
            'الحرس الثوري': 'IRGC',
            'حزب الله': 'Hezbollah',
            'الناتو': 'NATO',
            'الأمم المتحدة': 'UN',
        }
        
        self.military_terms = {
            'غارة جوية': 'air_strike',
            'قصف مدفعي': 'artillery',
            'ضربة جوية': 'air_strike',
            'تحليق': 'air_activity',
            'طائرة مسيرة': 'drone',
            'اشتباك': 'combat',
            'انفجار': 'explosion',
            'تفجير': 'explosion',
            'هجوم': 'attack',
            'عاجل': 'urgent',
        }
    
    def extract_locations(self, text: str) -> List[Dict[str, Any]]:
        """استخراج المواقع من النص"""
        locations = []
        
        for city, data in self.cities.items():
            if city in text:
                locations.append({
                    'name': city,
                    'type': 'city',
                    'lat': data['lat'],
                    'lng': data['lng'],
                    'country': data['country']
                })
        
        for country, code in self.countries.items():
            if country in text:
                locations.append({
                    'name': country,
                    'type': 'country',
                    'code': code
                })
        
        return locations
    
    def extract_organizations(self, text: str) -> List[Dict[str, str]]:
        """استخراج المنظمات من النص"""
        organizations = []
        
        for org, code in self.organizations.items():
            if org in text:
                organizations.append({
                    'name': org,
                    'code': code
                })
        
        return organizations
    
    def extract_military_terms(self, text: str) -> List[Dict[str, str]]:
        """استخراج المصطلحات العسكرية"""
        terms = []
        
        for term, event_type in self.military_terms.items():
            if term in text:
                terms.append({
                    'term': term,
                    'event_type': event_type
                })
        
        return terms
    
    def extract_numbers(self, text: str) -> Dict[str, int]:
        """استخراج الأرقام (قتلى، جرحى)"""
        numbers = {
            'dead': 0,
            'injured': 0
        }
        
        # قتلى
        dead_match = re.search(r'(\d+)\s*قتلى', text)
        if dead_match:
            numbers['dead'] = int(dead_match.group(1))
        
        dead_match2 = re.search(r'(\d+)\s*شهداء', text)
        if dead_match2:
            numbers['dead'] = int(dead_match2.group(1))
        
        # جرحى
        injured_match = re.search(r'(\d+)\s*جرحى', text)
        if injured_match:
            numbers['injured'] = int(injured_match.group(1))
        
        injured_match2 = re.search(r'(\d+)\s*مصابين', text)
        if injured_match2:
            numbers['injured'] = int(injured_match2.group(1))
        
        return numbers
    
    def extract_sentiment(self, text: str) -> Dict[str, Any]:
        """تحليل المشاعر في النص"""
        positive_words = ['نجاح', 'انتصار', 'تحرير', 'استقرار', 'أمان']
        negative_words = ['قتلى', 'شهداء', 'دمار', 'كارثة', 'مجزرة', 'هجوم', 'غارة', 'قصف']
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        
        total = positive_count + negative_count
        if total > 0:
            score = (positive_count - negative_count) / total
        else:
            score = 0
        
        if score > 0.3:
            label = 'positive'
        elif score < -0.3:
            label = 'negative'
        else:
            label = 'neutral'
        
        return {
            'score': score,
            'positive': positive_count,
            'negative': negative_count,
            'label': label
        }
    
    def extract_all(self, text: str) -> Dict[str, Any]:
        """استخراج جميع الكيانات من النص"""
        return {
            'locations': self.extract_locations(text),
            'organizations': self.extract_organizations(text),
            'military_terms': self.extract_military_terms(text),
            'numbers': self.extract_numbers(text),
            'sentiment': self.extract_sentiment(text),
            'timestamp': datetime.now().isoformat()
        }


# Singleton instance
entity_extractor = EntityExtractor()
