import pika
import json
import logging
from app.config import get_settings
from app.models import MatchingResultMessage

logger = logging.getLogger(__name__)

class RabbitMQProducer:
    """Sends matching results back to response queue"""
    
    def __init__(self):
        self.settings = get_settings()
        self.connection = None
        self.channel = None
    
    def connect(self):
        """Establish connection to RabbitMQ"""
        credentials = pika.PlainCredentials(
            self.settings.rabbitmq_user,
            self.settings.rabbitmq_password
        )
        
        parameters = pika.ConnectionParameters(
            host=self.settings.rabbitmq_host,
            port=self.settings.rabbitmq_port,
            virtual_host=self.settings.rabbitmq_vhost,
            credentials=credentials
        )
        
        self.connection = pika.BlockingConnection(parameters)
        self.channel = self.connection.channel()
        
        logger.info("Connected to RabbitMQ for publishing")
    
    def send_matching_results(self, result: MatchingResultMessage):
        """Send matching results to response queue"""
        
        if not self.channel:
            self.connect()
        
        # Serialize to JSON
        message_body = result.model_dump_json()
        
        # Publish to exchange
        self.channel.basic_publish(
            exchange=self.settings.exchange_name,
            routing_key=self.settings.response_routing_key,
            body=message_body,
            properties=pika.BasicProperties(
                content_type='application/json',
                delivery_mode=2  # Persistent
            )
        )
        
        logger.info(f"Sent matching results. BatchId: {result.batchId}, "
                   f"Matches: {len(result.matches)}, "
                   f"Unmatched: {len(result.unmatchedRequests)}")
    
    def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("Closed RabbitMQ connection")