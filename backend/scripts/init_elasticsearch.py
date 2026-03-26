#!/usr/bin/env python3
"""
Initialize Elasticsearch indices for ConflictRadar
"""

import asyncio
import os
from elasticsearch import AsyncElasticsearch
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def init_elasticsearch():
    """Create indices and mappings in Elasticsearch"""
    
    # Use the service name from docker-compose
    es_host = os.getenv('ELASTICSEARCH_HOST', 'elasticsearch')
    es_port = os.getenv('ELASTICSEARCH_PORT', '9200')
    es_url = f"http://{es_host}:{es_port}"
    
    logger.info(f"Connecting to Elasticsearch at {es_url}")
    
    es = AsyncElasticsearch([es_url])
    
    try:
        # Check if connected
        info = await es.info()
        logger.info(f"✅ Connected to Elasticsearch: {info['version']['number']}")
        
        # Events index mapping
        events_mapping = {
            'mappings': {
                'properties': {
                    'id': {'type': 'keyword'},
                    'title': {'type': 'text', 'analyzer': 'arabic', 'fields': {'keyword': {'type': 'keyword'}}},
                    'description': {'type': 'text', 'analyzer': 'arabic'},
                    'event_type': {'type': 'keyword'},
                    'severity': {'type': 'keyword'},
                    'status': {'type': 'keyword'},
                    'lat': {'type': 'float'},
                    'lng': {'type': 'float'},
                    'location': {'type': 'geo_point'},
                    'location_name': {'type': 'text', 'analyzer': 'arabic'},
                    'country_code': {'type': 'keyword'},
                    'occurred_at': {'type': 'date'},
                    'created_at': {'type': 'date'},
                    'confidence_score': {'type': 'float'},
                    'ai_summary': {'type': 'text', 'analyzer': 'arabic'},
                    'entities': {'type': 'object'},
                    'tags': {'type': 'keyword'}
                }
            },
            'settings': {
                'number_of_shards': 1,
                'number_of_replicas': 0,
                'analysis': {
                    'analyzer': {
                        'arabic': {
                            'type': 'arabic'
                        }
                    }
                }
            }
        }
        
        # Create events index
        if not await es.indices.exists(index='events'):
            await es.indices.create(index='events', **events_mapping)
            logger.info("✅ Created 'events' index")
        else:
            logger.info("⚠️ 'events' index already exists")
        
        # Military assets index
        assets_mapping = {
            'mappings': {
                'properties': {
                    'id': {'type': 'keyword'},
                    'asset_type': {'type': 'keyword'},
                    'identifier': {'type': 'keyword'},
                    'model': {'type': 'text'},
                    'lat': {'type': 'float'},
                    'lng': {'type': 'float'},
                    'location': {'type': 'geo_point'},
                    'country_code': {'type': 'keyword'},
                    'last_seen': {'type': 'date'},
                    'is_active': {'type': 'boolean'}
                }
            }
        }
        
        if not await es.indices.exists(index='military_assets'):
            await es.indices.create(index='military_assets', **assets_mapping)
            logger.info("✅ Created 'military_assets' index")
        else:
            logger.info("⚠️ 'military_assets' index already exists")
        
        # Index sample data
        await index_sample_data(es)
        
        logger.info("✅ Elasticsearch initialization complete!")
        
    except Exception as e:
        logger.error(f"❌ Error initializing Elasticsearch: {e}")
    finally:
        await es.close()


async def index_sample_data(es):
    """Index sample events for testing"""
    try:
        # Check if we already have data
        count = await es.count(index='events')
        if count['count'] > 0:
            logger.info(f"⚠️ Already have {count['count']} events, skipping sample data")
            return
        
        # Sample events
        sample_events = [
            {
                'title': 'تحركات عسكرية في شمال سوريا',
                'description': 'رصد تحركات لآليات عسكرية ثقيلة',
                'event_type': 'military_movement',
                'severity': 'warning',
                'lat': 36.2,
                'lng': 37.1,
                'location': {'lat': 36.2, 'lon': 37.1},
                'location_name': 'حلب',
                'country_code': 'SY',
                'status': 'confirmed',
                'confidence_score': 0.85
            },
            {
                'title': 'اجتماع طارئ لمجلس الأمن',
                'description': 'مناقشة التصعيد الإقليمي',
                'event_type': 'political',
                'severity': 'critical',
                'lat': 40.7,
                'lng': -74.0,
                'location': {'lat': 40.7, 'lon': -74.0},
                'location_name': 'نيويورك',
                'country_code': 'US',
                'status': 'confirmed',
                'confidence_score': 0.95
            },
            {
                'title': 'إطلاق نار على الحدود',
                'description': 'تبادل لإطلاق النار بين القوات',
                'event_type': 'border_incident',
                'severity': 'critical',
                'lat': 32.0,
                'lng': 35.8,
                'location': {'lat': 32.0, 'lon': 35.8},
                'location_name': 'الحدود الأردنية',
                'country_code': 'JO',
                'status': 'pending',
                'confidence_score': 0.70
            }
        ]
        
        for event in sample_events:
            event['occurred_at'] = datetime.now().isoformat()
            event['created_at'] = datetime.now().isoformat()
            
            await es.index(index='events', document=event)
        
        logger.info(f"✅ Indexed {len(sample_events)} sample events")
        
    except Exception as e:
        logger.error(f"❌ Error indexing sample data: {e}")


if __name__ == '__main__':
    asyncio.run(init_elasticsearch())
