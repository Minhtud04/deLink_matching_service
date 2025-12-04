import pika
import json
import logging
import time
from datetime import datetime
from app.config import get_settings
from app.models import MatchingRequestMessage, MatchingResultMessage
from app.algorithms import get_matching_algorithm
from app.rabbitmq_producer import RabbitMQProducer

logger = logging.getLogger(__name__)

class RabbitMQConsumer:
    """Listens to request queue and processes matching"""
    
    def __init__(self):
        self.settings = get_settings()
        self.algorithm = get_matching_algorithm()
        self.producer = RabbitMQProducer()
        self.connection = None
        self.channel = None
        self.should_stop = False  # Flag to control the consumer loop
        self.retry_count = 0
        self.max_retries = 3  # Max retries for failed messages
    
    def connect(self):
        """Establish connection to RabbitMQ"""
        try:
            credentials = pika.PlainCredentials(
                self.settings.rabbitmq_user,
                self.settings.rabbitmq_password
            )
            
            parameters = pika.ConnectionParameters(
                host=self.settings.rabbitmq_host,
                port=self.settings.rabbitmq_port,
                virtual_host=self.settings.rabbitmq_vhost,
                credentials=credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            
            # Declare queue (idempotent)
            self.channel.queue_declare(queue=self.settings.request_queue, durable=True)
            
            # Set prefetch count - CRITICAL for processing one batch at a time
            self.channel.basic_qos(prefetch_count=1)
            
            logger.info(f"✓ Connected to RabbitMQ, listening on: {self.settings.request_queue}")
            return True
            
        except Exception as e:
            logger.error(f"✗ Failed to connect to RabbitMQ: {e}")
            return False
    
    def callback(self, ch, method, properties, body):
        """Process incoming matching request"""
        
        try:
            logger.info("=" * 50)
            logger.info("=== Received matching request ===")
            
            # Parse message
            message_dict = json.loads(body)
            request_message = MatchingRequestMessage(**message_dict)
            
            logger.info(f"BatchId: {request_message.batchId}")
            logger.info(f"Pending Requests: {len(request_message.pendingRequests)}")
            logger.info(f"Available Alumni: {len(request_message.availableAlumni)}")
            
            # Run matching algorithm
            logger.info("Running matching algorithm...")
            matches, unmatched = self.algorithm.match(
                request_message.pendingRequests,
                request_message.availableAlumni
            )
            
            logger.info(f"✓ Generated {len(matches)} matches")
            logger.info(f"✓ {len(unmatched)} unmatched requests")
            
            # Create result message
            result = MatchingResultMessage(
                batchId=request_message.batchId,
                timestamp=datetime.now(),
                matches=matches,
                unmatchedRequests=unmatched
            )
            
            # Ensure producer is connected before sending
            if not self.producer.connection or self.producer.connection.is_closed:
                logger.warning("Producer disconnected, reconnecting...")
                self.producer.connect()
            
            # Send results back
            logger.info("Sending results to response queue...")
            self.producer.send_matching_results(result)
            logger.info("✓ Results sent successfully")
            
            # CRITICAL: Acknowledge message AFTER successful processing
            ch.basic_ack(delivery_tag=method.delivery_tag)
            logger.info("✓ Message acknowledged")
            
            # Reset retry count on success
            self.retry_count = 0
            
            logger.info("=== Matching request completed successfully ===")
            logger.info("=" * 50)
            
        except json.JSONDecodeError as e:
            logger.error(f"✗ Invalid JSON in message: {e}")
            # Don't requeue invalid JSON - it will never work
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            
        except Exception as e:
            logger.error(f"✗ Error processing message: {e}", exc_info=True)
            
            # Increment retry count
            self.retry_count += 1
            
            # Only requeue if we haven't exceeded max retries
            should_requeue = self.retry_count < self.max_retries
            
            if should_requeue:
                logger.warning(f"Requeuing message (attempt {self.retry_count}/{self.max_retries})")
            else:
                logger.error(f"Max retries ({self.max_retries}) exceeded, rejecting message")
                self.retry_count = 0  # Reset for next message
            
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=should_requeue)
    
    def start_consuming(self):
        """
        Start listening to queue with automatic reconnection
        This is the main consumer loop that runs in a background thread
        """
        logger.info("Starting consumer loop...")
        
        # Main consumer loop - keeps running until stopped
        while not self.should_stop:
            try:
                # Connect to RabbitMQ if not connected
                if not self.connection or self.connection.is_closed:
                    logger.info("Establishing RabbitMQ connection...")
                    if not self.connect():
                        logger.error("Connection failed, retrying in 5 seconds...")
                        time.sleep(5)
                        continue
                
                # Connect producer if not connected
                if not self.producer.connection or self.producer.connection.is_closed:
                    logger.info("Establishing producer connection...")
                    self.producer.connect()
                
                # Set up consumer
                logger.info(f"Setting up consumer on queue: {self.settings.request_queue}")
                self.channel.basic_consume(
                    queue=self.settings.request_queue,
                    on_message_callback=self.callback,
                    auto_ack=False  # Manual acknowledgment for reliability
                )
                
                # Start consuming - this blocks until connection closes or error occurs
                logger.info("✓ Consumer ready, waiting for messages...")
                logger.info("To stop: press CTRL+C or call close()")
                self.channel.start_consuming()
                
            except KeyboardInterrupt:
                logger.info("Keyboard interrupt received, stopping consumer...")
                self.should_stop = True
                
            except pika.exceptions.ConnectionClosedByBroker as e:
                logger.warning(f"Connection closed by broker: {e}")
                logger.info("Reconnecting in 3 seconds...")
                time.sleep(3)
                # Loop will reconnect
                
            except pika.exceptions.AMQPChannelError as e:
                logger.error(f"Channel error: {e}")
                logger.info("Reconnecting in 3 seconds...")
                time.sleep(3)
                # Loop will reconnect
                
            except pika.exceptions.AMQPConnectionError as e:
                logger.error(f"Connection error: {e}")
                logger.info("Reconnecting in 5 seconds...")
                time.sleep(5)
                # Loop will reconnect
                
            except Exception as e:
                logger.error(f"Unexpected error in consumer loop: {e}", exc_info=True)
                logger.info("Reconnecting in 5 seconds...")
                time.sleep(5)
                # Loop will reconnect
        
        # Clean shutdown
        logger.info("Consumer loop stopped, closing connections...")
        self._cleanup()
    
    def _cleanup(self):
        """Internal cleanup method"""
        try:
            if self.channel and not self.channel.is_closed:
                self.channel.stop_consuming()
                self.channel.close()
                logger.info("✓ Channel closed")
        except Exception as e:
            logger.error(f"Error closing channel: {e}")
        
        try:
            if self.connection and not self.connection.is_closed:
                self.connection.close()
                logger.info("✓ Connection closed")
        except Exception as e:
            logger.error(f"Error closing connection: {e}")
        
        try:
            self.producer.close()
            logger.info("✓ Producer closed")
        except Exception as e:
            logger.error(f"Error closing producer: {e}")
    
    def close(self):
        """Public method to gracefully stop the consumer"""
        logger.info("Closing RabbitMQ consumer...")
        self.should_stop = True
        
        # If consuming, stop it
        try:
            if self.channel and not self.channel.is_closed:
                self.channel.stop_consuming()
        except Exception as e:
            logger.error(f"Error stopping consumer: {e}")
        
        # Cleanup will happen in the main loop
        logger.info("Consumer will close after current message processing")