#!/bin/bash

set -e

echo "🚀 Starting Research AI deployment..."

# Configuration
ENV_FILE=".env"
COMPOSE_FILE="docker-compose.yml"
NETWORK_NAME="ai4thai_net"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if required files exist
if [ ! -f "$ENV_FILE" ]; then
    print_error "Environment file $ENV_FILE not found!"
    exit 1
fi

if [ ! -f "$COMPOSE_FILE" ]; then
    print_error "Docker compose file $COMPOSE_FILE not found!"
    exit 1
fi

# Load environment variables
source $ENV_FILE

# Check required environment variables
if [ -z "$PATHUMMA_API_KEY" ]; then
    print_warning "PATHUMMA_API_KEY not set in environment"
fi

# Create external network
print_status "Creating Docker network: $NETWORK_NAME"
docker network create $NETWORK_NAME 2>/dev/null || print_warning "Network $NETWORK_NAME already exists"

# Stop existing containers
print_status "Stopping existing containers..."
docker-compose down --remove-orphans || true

# Clean up old containers
print_status "Cleaning up old containers..."
docker container prune -f
docker image prune -f

# Pull latest images
print_status "Pulling latest images..."
docker-compose pull || print_warning "Some images might not exist remotely"

# Build custom images
print_status "Building custom images..."
docker-compose build

# Start Redis first
print_status "Starting Redis..."
docker-compose up -d redis
sleep 5

# Start vLLM service
print_status "Starting vLLM service (this may take several minutes)..."
docker-compose up -d vllm-service

print_status "Waiting for vLLM to load model..."
# Wait up to 10 minutes for vLLM to be ready
timeout=600
counter=0
while [ $counter -lt $timeout ]; do
    if docker-compose exec -T vllm-service curl -f http://localhost:8000/health >/dev/null 2>&1; then
        print_success "vLLM service is ready!"
        break
    fi
    
    if [ $((counter % 30)) -eq 0 ]; then
        print_status "Still waiting for vLLM... (${counter}s elapsed)"
    fi
    
    sleep 10
    counter=$((counter + 10))
done

if [ $counter -ge $timeout ]; then
    print_error "vLLM service failed to start within timeout"
    docker-compose logs vllm-service --tail=50
    exit 1
fi

# Start main application
print_status "Starting Research AI backend..."
docker-compose up -d research-ai-service
sleep 30

# Verify all services
print_status "Verifying service health..."
python3 scripts/health_check.py --wait --timeout=120

# Show final status
print_status "Deployment completed! Services status:"
docker-compose ps

print_success "✅ Research AI is now running!"
print_status "Main API: http://localhost:1201"
print_status "vLLM API: http://localhost:8000"
print_status "Redis: localhost:6379"

print_status "You can check the health at: http://localhost:1201/health"
