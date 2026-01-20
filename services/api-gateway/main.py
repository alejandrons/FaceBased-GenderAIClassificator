from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
import uuid
import shutil
from celery import Celery
from pydantic import BaseModel
from typing import Optional, Dict, Any
import redis
import json

app = FastAPI(title="Gender Classification API Gateway", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis connection for result storage
redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)

# Celery configuration
celery_app = Celery(
    'worker',
    broker='redis://redis:6379/0',
    backend='redis://redis:6379/0'
)

# Configuration
UPLOAD_DIR = "/app/shared/images"
MODEL_SERVER_URL = "http://model-server:8501/v1/models/gender_model:predict"

class PredictionResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    message: Optional[str] = None

class StatusResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    message: Optional[str] = None



@app.get("/")
async def root():
    return {"message": "Gender Classification API Gateway", "version": "1.0.0"}

@app.post("/predict", response_model=PredictionResponse)
async def predict(file: UploadFile = File(...)):
    """
    Upload image and trigger prediction task.
    """
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Generate unique task ID
        task_id = str(uuid.uuid4())
        
        # Create upload directory if it doesn't exist
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        
        # Save uploaded file with UUID
        file_extension = os.path.splitext(file.filename)[1]
        filename = f"{task_id}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Initialize task status in Redis
        redis_client.set(f"task:{task_id}:status", "PENDING")
        redis_client.set(f"task:{task_id}:filename", filename)
        
        # Trigger Celery task by name
        celery_app.send_task('worker.celery_app.process_image_task', args=[task_id, file_path])
        
        return PredictionResponse(
            task_id=task_id,
            status="PENDING",
            message="Image uploaded and processing started"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.get("/status/{task_id}", response_model=StatusResponse)
async def get_status(task_id: str):
    """
    Get prediction status and result.
    """
    try:
        # Get status from Redis
        status = redis_client.get(f"task:{task_id}:status")
        
        if not status:
            raise HTTPException(status_code=404, detail="Task not found")
        
        # Get result if completed
        result = None
        message = None
        
        if status == "COMPLETED":
            result_str = redis_client.get(f"task:{task_id}:result")
            if result_str:
                result = json.loads(result_str)
            message = "Prediction completed successfully"
        elif status == "FAILED":
            error = redis_client.get(f"task:{task_id}:error")
            message = f"Processing failed: {error}" if error else "Processing failed"
        elif status == "PROCESSING":
            message = "Image is being processed"
        else:
            message = "Task is pending"
        
        return StatusResponse(
            task_id=task_id,
            status=status,
            result=result,
            message=message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")

@app.delete("/task/{task_id}")
async def delete_task(task_id: str):
    """
    Clean up task data.
    """
    try:
        # Get filename
        filename = redis_client.get(f"task:{task_id}:filename")
        
        # Delete Redis keys
        keys = [
            f"task:{task_id}:status",
            f"task:{task_id}:result", 
            f"task:{task_id}:error",
            f"task:{task_id}:filename"
        ]
        for key in keys:
            redis_client.delete(key)
        
        # Delete image file if exists
        if filename:
            file_path = os.path.join(UPLOAD_DIR, filename)
            if os.path.exists(file_path):
                os.remove(file_path)
        
        return {"message": "Task cleaned up successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")

@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    try:
        # Check Redis connection
        redis_client.ping()
        
        # Check Celery worker availability
        inspect = celery_app.control.inspect()
        active_workers = inspect.active()
        
        return {
            "status": "healthy",
            "redis": "connected",
            "celery_workers": len(active_workers) if active_workers else 0
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)