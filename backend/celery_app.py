"""
Celery Application Configuration
مهام الخلفية وجدولة جمع البيانات
"""

from celery import Celery
import os
from kombu import Queue, Exchange

# Redis configuration
REDIS_HOST = os.getenv('REDIS_HOST', 'redis')
REDIS_PORT = os.getenv('REDIS_PORT', 6379)
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')
REDIS_URL = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/0"

# Create Celery app
celery_app = Celery(
    'conflictradar',
    broker=REDIS_URL,
    backend=f"{REDIS_URL}1",
    include=[
        'app.workers.ingest_tasks',
        'app.workers.analysis_tasks',
        'app.workers.broadcast_tasks',
    ]
)

# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    result_expires=3600,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
    
    task_queues=(
        Queue('default', Exchange('default'), routing_key='default'),
        Queue('ingestion', Exchange('ingestion'), routing_key='ingestion'),
        Queue('analysis', Exchange('analysis'), routing_key='analysis'),
        Queue('broadcast', Exchange('broadcast'), routing_key='broadcast'),
    ),
    task_default_queue='default',
    
    # Beat schedule (periodic tasks)
    beat_schedule={
        # ADSB every 15 seconds
        'fetch-adsb-data': {
            'task': 'app.workers.ingest_tasks.fetch_adsb_aircraft',
            'schedule': 15.0,
            'options': {'queue': 'ingestion'}
        },
        # Telegram every 20 seconds
        'fetch-telegram-messages': {
            'task': 'app.workers.ingest_tasks.fetch_telegram_messages',
            'schedule': 20.0,
            'options': {'queue': 'ingestion'}
        },
        # Twitter every 30 seconds
        'fetch-twitter-posts': {
            'task': 'app.workers.ingest_tasks.fetch_twitter_posts',
            'schedule': 30.0,
            'options': {'queue': 'ingestion'}
        },
        # Market data every minute
        'fetch-market-data': {
            'task': 'app.workers.ingest_tasks.fetch_market_data',
            'schedule': 60.0,
            'options': {'queue': 'ingestion'}
        },
        # NLP Analysis every 30 seconds
        'process-unanalyzed-events': {
            'task': 'app.workers.analysis_tasks.process_unanalyzed_events',
            'schedule': 30.0,
            'options': {'queue': 'analysis'}
        },
        # Tension index update every minute
        'update-tension-index': {
            'task': 'app.workers.analysis_tasks.update_global_tension_index',
            'schedule': 60.0,
            'options': {'queue': 'analysis'}
        },
    }
)


if __name__ == '__main__':
    celery_app.start()
