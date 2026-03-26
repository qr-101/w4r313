#!/usr/bin/env python3
"""
Initialize Elasticsearch indices for ConflictRadar
"""

import asyncio
import os
from elasticsearch import AsyncElasticsearch
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def init_elasticsearch():
    """Create indices and mappings in Elasticsearch"""
    
    es = AsyncElasticsearch(['http://localhost:9200'])
    
    try:
        # Check if connected
        info = await es.info()
        logger.info(f"Connected to Elasticsearch: {info['version']['number']}")
        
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
        
        logger.info("✅ Elasticsearch initialization complete!")
        
    except Exception as e:
        logger.error(f"❌ Error initializing Elasticsearch: {e}")
    finally:
        await es.close()


if __name__ == '__main__':
    asyncio.run(init_elasticsearch())
