# Gender Classification CNN - Production Microservices

🤖 **Gender Detection AI** - A production-ready microservices architecture for gender classification using Convolutional Neural Networks.

## 🏗️ Architecture Overview

This application implements a scalable microservices architecture with the following components:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   API Gateway   │    │   Message       │
│   (Streamlit)   │◄──►│   (FastAPI)     │◄──►│   Broker        │
│   Port: 8501    │    │   Port: 8000    │    │   (Redis)       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   Async Worker  │◄──►│   Model Server  │
                       │   (Celery)      │    │   (TF Serving)  │
                       └─────────────────┘    └─────────────────┘
```

### 📋 Services

1. **Frontend (Streamlit)** - Clean UI with file upload and real-time polling
2. **API Gateway (FastAPI)** - Orchestrator with UUID task management
3. **Message Broker (Redis)** - Task queuing and result storage
4. **Async Worker (Celery)** - Image preprocessing and model inference
5. **Model Server (TensorFlow Serving)** - Isolated model serving

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.9+ (for model conversion)
- Your trained gender classification model (.h5 format)

### 1. Clone and Setup

```bash
git clone <repository-url>
cd FaceBased-GenderAIClassificator

# Make setup script executable (Linux/Mac)
chmod +x setup.sh

# Run setup script
./setup.sh
```

### 2. Convert Your Model

If you have a model file with a different name:

```bash
python convert_model.py --input /path/to/your/model.h5 --output ./shared/volumes/models/1
```

### 3. Start Services

```bash
# Start all services
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Access the Application

- **Frontend UI**: http://localhost:8501
- **API Gateway**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 📁 Project Structure

```
FaceBased-GenderAIClassificator/
├── services/
│   ├── api-gateway/          # FastAPI orchestrator
│   │   ├── main.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── frontend/             # Streamlit UI
│   │   ├── app.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── worker/               # Celery worker
│       ├── celery_app.py
│       ├── image_processor.py
│       ├── Dockerfile
│       └── requirements.txt
├── shared/
│   └── volumes/
│       ├── images/           # Uploaded images
│       └── models/           # Converted models
├── config/
├── docker-compose.yml
├── convert_model.py
├── setup.sh
└── README.md
```

## 🔧 Configuration

### Environment Variables

Key configuration options in `.env`:

```bash
# Service URLs
REDIS_URL=redis://redis:6379/0
API_BASE_URL=http://api-gateway:8000
MODEL_SERVER_URL=http://model-server:8501/v1/models/gender_model:predict

# Model Configuration
MODEL_NAME=gender_model
TARGET_IMAGE_SIZE=200

# Performance
CELERY_WORKER_CONCURRENCY=2
```

### Model Requirements

- **Input Shape**: `(200, 200, 3)` - RGB images resized to 200x200
- **Output**: Binary classification (Female/Male)
- **Format**: TensorFlow SavedModel (converted from .h5)

## 📊 API Endpoints

### API Gateway (Port 8000)

#### Upload and Predict
```http
POST /predict
Content-Type: multipart/form-data

file: <image_file>
```

#### Check Status
```http
GET /status/{task_id}
```

#### Health Check
```http
GET /health
```

### Response Format

```json
{
  "task_id": "uuid-string",
  "status": "COMPLETED",
  "result": {
    "predicted_gender": "Male",
    "confidence": 0.95,
    "probabilities": {
      "female": 0.05,
      "male": 0.95
    }
  }
}
```

## 🔄 Workflow

1. **Upload**: User uploads image via Streamlit frontend
2. **Queue**: API Gateway assigns UUID and queues Celery task
3. **Process**: Worker preprocesses image (resize, normalize)
4. **Predict**: Worker calls TensorFlow Serving for inference
5. **Store**: Results stored in Redis
6. **Poll**: Frontend polls status endpoint until ready
7. **Display**: Results shown with confidence scores

## 🐳 Docker Services

### Service Details

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| Frontend | Custom | 8501 | Streamlit UI |
| API Gateway | Custom | 8000 | FastAPI orchestrator |
| Worker | Custom | - | Celery async processing |
| Redis | redis:7-alpine | 6379 | Message broker & storage |
| Model Server | tensorflow/serving:2.11.0 | 8501 | TF Serving model |

### Scaling

```bash
# Scale worker instances
docker-compose up -d --scale worker=4

# Add monitoring (Flower)
docker-compose --profile monitoring up -d
```

## 📈 Monitoring

### Flower (Celery Monitoring)

Enable monitoring profile:

```bash
docker-compose --profile monitoring up -d
```

Access Flower at: http://localhost:5555

### Health Checks

All services include health checks:

```bash
# Check all service health
docker-compose ps

# Check specific service logs
docker-compose logs -f api-gateway
```

## 🛠️ Development

### Local Development

```bash
# Install dependencies
pip install -r services/api-gateway/requirements.txt
pip install -r services/worker/requirements.txt
pip install -r services/frontend/requirements.txt

# Start services locally (requires Redis)
redis-server
cd services/api-gateway && uvicorn main:app --reload
cd services/worker && celery -A celery_app worker --loglevel=info
cd services/frontend && streamlit run app.py
```

### Testing

```bash
# Test API endpoints
curl -X POST "http://localhost:8000/predict" -F "file=@test_image.jpg"

# Check task status
curl "http://localhost:8000/status/{task_id}"
```

## 🔒 Security Considerations

- CORS configured for frontend access
- File type validation (images only)
- UUID-based task isolation
- Container isolation via Docker networks
- No sensitive data in environment variables

## 🐛 Troubleshooting

### Common Issues

1. **Model not loading**
   - Ensure model is converted to SavedModel format
   - Check model path in shared/volumes/models/1/

2. **Worker not processing**
   - Verify Redis connection
   - Check Celery worker logs: `docker-compose logs worker`

3. **Frontend can't connect to API**
   - Check network configuration
   - Verify API Gateway is running

4. **Memory issues**
   - Reduce worker concurrency
   - Monitor Docker resource usage

### Logs

```bash
# View all logs
docker-compose logs -f

# View specific service
docker-compose logs -f api-gateway
docker-compose logs -f worker
docker-compose logs -f frontend
```

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📞 Support

For issues and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review service logs for error details

---

🚀 **Powered by Gemini AI** | Built with ❤️ using Streamlit, FastAPI, Celery & TensorFlow Serving