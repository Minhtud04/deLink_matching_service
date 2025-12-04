from fastapi import FastAPI
from contextlib import asynccontextmanager
import threading
import logging
from app.rabbitmq_consumer import RabbitMQConsumer
from app.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()
consumer = None
consumer_thread = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI app"""
    global consumer, consumer_thread
    
    # Startup: Start RabbitMQ consumer in background thread
    logger.info("Starting matching service...")
    consumer = RabbitMQConsumer()
    consumer_thread = threading.Thread(target=consumer.start_consuming, daemon=True)
    consumer_thread.start()
    logger.info("RabbitMQ consumer started")
    
    yield
    
    # Shutdown: Close connections
    logger.info("Shutting down matching service...")
    if consumer:
        consumer.close()

app = FastAPI(
    title="TigerLink Matching Service",
    description="Microservice for matching students with alumni mentors",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/")
def root():
    """Health check endpoint"""
    return {
        "service": "TigerLink Matching Service",
        "status": "running",
        "algorithm": settings.algorithm_type
    }

@app.get("/health")
def health():
    """Detailed health check"""
    return {
        "status": "healthy",
        "algorithm": settings.algorithm_type,
        "rabbitmq_host": settings.rabbitmq_host,
        "request_queue": settings.request_queue,
        "response_queue": settings.response_queue
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)