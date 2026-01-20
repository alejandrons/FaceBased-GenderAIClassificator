#!/bin/bash

# Gender Classification CNN - Setup Script
# This script prepares the environment and converts the model

set -e

echo "🚀 Setting up Gender Classification CNN Microservices..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p shared/volumes/images
mkdir -p shared/volumes/models/1
mkdir -p logs

# Check if model file exists
MODEL_FILE="model.h5"
if [ ! -f "$MODEL_FILE" ]; then
    echo "⚠️  Model file '$MODEL_FILE' not found in current directory."
    echo "   Please place your .h5 model file in the project root and name it 'model.h5'"
    echo "   Or run: python convert_model.py --input /path/to/your/model.h5"
    echo ""
    echo "   Continuing with setup anyway..."
else
    echo "🤖 Found model file: $MODEL_FILE"
    
    # Convert model to SavedModel format
    echo "🔄 Converting model to SavedModel format..."
    python convert_model.py --input "$MODEL_FILE" --output "./shared/volumes/models/1"
    
    if [ $? -eq 0 ]; then
        echo "✅ Model conversion completed successfully!"
    else
        echo "❌ Model conversion failed. Please check the error above."
        exit 1
    fi
fi

# Set proper permissions
echo "🔐 Setting permissions..."
chmod +x convert_model.py
chmod -R 755 shared/volumes/

# Build Docker images
echo "🐳 Building Docker images..."
docker-compose build

echo ""
echo "✅ Setup completed successfully!"
echo ""
echo "🎯 Next steps:"
echo "   1. Make sure your model file is converted (see above)"
echo "   2. Run: docker-compose up -d"
echo "   3. Access the application at: http://localhost:8501"
echo "   4. API Gateway available at: http://localhost:8000"
echo "   5. For monitoring, run: docker-compose --profile monitoring up -d"
echo ""
echo "📚 For more information, see README.md"