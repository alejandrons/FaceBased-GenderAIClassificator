from celery import Celery
import os
import logging
import sys

# Add current directory to Python path
sys.path.insert(0, '/app')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Celery configuration
celery_app = Celery(
    'worker',
    broker='redis://redis:6379/0',
    backend='redis://redis:6379/0'
)

# Celery settings
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

@celery_app.task(bind=True, name='worker.celery_app.process_image_task')
def process_image_task(self, task_id: str, image_path: str):
    """
    Celery task to process image and get prediction from model server.
    """
    # Import ImageProcessor with fallback for different import methods
    try:
        from image_processor import ImageProcessor
    except ImportError:
        from .image_processor import ImageProcessor
    
    import redis
    import json
    
    # Redis connection for status updates
    redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)
    
    try:
        # Update task status
        redis_client.set(f"task:{task_id}:status", "PROCESSING")
        logger.info(f"Started processing task {task_id}")
        
        # Initialize image processor
        processor = ImageProcessor()
        
        # Process image and get prediction
        result = processor.process_and_predict(image_path)
        
        # Store result in Redis
        redis_client.set(f"task:{task_id}:status", "COMPLETED")
        redis_client.set(f"task:{task_id}:result", json.dumps(result))
        
        logger.info(f"Completed processing task {task_id}")
        return result
        
    except Exception as e:
        # Store error in Redis
        redis_client.set(f"task:{task_id}:status", "FAILED")
        redis_client.set(f"task:{task_id}:error", str(e))
        logger.error(f"Failed processing task {task_id}: {str(e)}")
        raise

if __name__ == "__main__":
    celery_app.start()