"""
Geocoding Service
تحويل أسماء المواقع إلى إحداثيات جغرافية
"""

import logging
import asyncio
import aiohttp
import os
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)


class Geocoder:
    """تحويل المواقع إلى إحداثيات جغرافية"""
    
    def __init__(self):
        self.mapbox_token = os.getenv('MAPBOX_GEOCODING_TOKEN', '')
        self.nominatim_user_agent = os.getenv('NOMINATIM_USER_AGENT', 'conflictradar/1.0')
        
        # إحداثيات مسبقة للمدن السورية
        self.city_coordinates = {
            'دمشق': {'lat': 33.5138, 'lng': 36.2765, 'country': 'SY', 'confidence': 1.0},
            'حلب': {'lat': 36.2028, 'lng': 37.1340, 'country': 'SY', 'confidence': 1.0},
            'إدلب': {'lat': 35.9314, 'lng': 36.6331, 'country': 'SY', 'confidence': 1.0},
            'حمص': {'lat': 34.7322, 'lng': 36.7153, 'country': 'SY', 'confidence': 1.0},
            'الرقة': {'lat': 35.9500, 'lng': 39.0100, 'country': 'SY', 'confidence': 1.0},
            'دير الزور': {'lat': 35.3400, 'lng': 40.1500, 'country': 'SY', 'confidence': 1.0},
            'الحسكة': {'lat': 36.5100, 'lng': 40.7400, 'country': 'SY', 'confidence': 1.0},
            'القامشلي': {'lat': 37.0500, 'lng': 41.2100, 'country': 'SY', 'confidence': 1.0},
            'طرطوس': {'lat': 34.8833, 'lng': 35.8833, 'country': 'SY', 'confidence': 1.0},
            'اللاذقية': {'lat': 35.5167, 'lng': 35.7833, 'country': 'SY', 'confidence': 1.0},
            'بغداد': {'lat': 33.3152, 'lng': 44.3661, 'country': 'IQ', 'confidence': 1.0},
            'الموصل': {'lat': 36.3400, 'lng': 43.1300, 'country': 'IQ', 'confidence': 1.0},
            'طهران': {'lat': 35.6892, 'lng': 51.3890, 'country': 'IR', 'confidence': 1.0},
            'أنقرة': {'lat': 39.9334, 'lng': 32.8597, 'country': 'TR', 'confidence': 1.0},
            'إسطنبول': {'lat': 41.0082, 'lng': 28.9784, 'country': 'TR', 'confidence': 1.0},
            'موسكو': {'lat': 55.7558, 'lng': 37.6173, 'country': 'RU', 'confidence': 1.0},
            'واشنطن': {'lat': 38.9072, 'lng': -77.0369, 'country': 'US', 'confidence': 1.0},
            'لندن': {'lat': 51.5074, 'lng': -0.1278, 'country': 'UK', 'confidence': 1.0},
            'باريس': {'lat': 48.8566, 'lng': 2.3522, 'country': 'FR', 'confidence': 1.0},
            'برلين': {'lat': 52.5200, 'lng': 13.4050, 'country': 'DE', 'confidence': 1.0},
            'بكين': {'lat': 39.9042, 'lng': 116.4074, 'country': 'CN', 'confidence': 1.0},
        }
        
        # مناطق في سوريا
        self.region_coordinates = {
            'ريف دمشق': {'lat': 33.5000, 'lng': 36.3000, 'country': 'SY', 'confidence': 0.8},
            'ريف حلب': {'lat': 36.2000, 'lng': 37.1500, 'country': 'SY', 'confidence': 0.8},
            'غوطة دمشق': {'lat': 33.4800, 'lng': 36.4000, 'country': 'SY', 'confidence': 0.8},
            'بادية الشام': {'lat': 34.5000, 'lng': 38.5000, 'country': 'SY', 'confidence': 0.7},
            'الجزيرة السورية': {'lat': 36.5000, 'lng': 40.5000, 'country': 'SY', 'confidence': 0.7},
        }
    
    async def geocode_with_mapbox(self, location: str) -> Optional[Dict[str, Any]]:
        """جلب الإحداثيات من Mapbox API"""
        if not self.mapbox_token:
            return None
        
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{location}.json"
                params = {
                    'access_token': self.mapbox_token,
                    'language': 'ar',
                    'limit': 1
                }
                
                async with session.get(url, params=params) as response:
                    data = await response.json()
                    
                    if data.get('features'):
                        feature = data['features'][0]
                        coordinates = feature['geometry']['coordinates']
                        
                        return {
                            'lat': coordinates[1],
                            'lng': coordinates[0],
                            'name': feature['place_name'],
                            'confidence': feature.get('relevance', 0.5)
                        }
            
        except Exception as e:
            logger.error(f"Error geocoding with Mapbox: {e}")
        
        return None
    
    async def geocode_with_nominatim(self, location: str) -> Optional[Dict[str, Any]]:
        """جلب الإحداثيات من Nominatim (OpenStreetMap)"""
        try:
            async with aiohttp.ClientSession() as session:
                url = "https://nominatim.openstreetmap.org/search"
                params = {
                    'q': location,
                    'format': 'json',
                    'limit': 1,
                    'accept-language': 'ar'
                }
                headers = {'User-Agent': self.nominatim_user_agent}
                
                async with session.get(url, params=params, headers=headers) as response:
                    data = await response.json()
                    
                    if data:
                        return {
                            'lat': float(data[0]['lat']),
                            'lng': float(data[0]['lon']),
                            'name': data[0]['display_name'],
                            'confidence': 0.7
                        }
            
        except Exception as e:
            logger.error(f"Error geocoding with Nominatim: {e}")
        
        return None
    
    async def geocode(self, location: str) -> Dict[str, Any]:
        """تحويل الموقع إلى إحداثيات"""
        # أولاً: البحث في القاموس المسبق
        if location in self.city_coordinates:
            return self.city_coordinates[location]
        
        if location in self.region_coordinates:
            return self.region_coordinates[location]
        
        # ثانياً: محاولة Mapbox
        result = await self.geocode_with_mapbox(location)
        if result:
            return result
        
        # ثالثاً: محاولة Nominatim
        result = await self.geocode_with_nominatim(location)
        if result:
            return result
        
        # افتراضي: وسط المنطقة
        return {
            'lat': 35.0000,
            'lng': 38.0000,
            'country': 'SY',
            'confidence': 0.3
        }
    
    def batch_geocode(self, locations: list) -> Dict[str, Dict[str, Any]]:
        """تحويل مجموعة من المواقع"""
        results = {}
        
        for location in locations:
            # استخدم asyncio.run للتشغيل المتزامن
            try:
                result = asyncio.run(self.geocode(location))
                results[location] = result
            except Exception as e:
                logger.error(f"Error geocoding {location}: {e}")
                results[location] = {
                    'lat': 35.0000,
                    'lng': 38.0000,
                    'country': 'SY',
                    'confidence': 0.0
                }
        
        return results


# Singleton instance
geocoder = Geocoder()
