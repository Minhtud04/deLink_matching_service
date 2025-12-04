from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # RabbitMQ Configuration
    rabbitmq_host: str = "localhost"
    rabbitmq_port: int = 5672
    rabbitmq_user: str = "guest"
    rabbitmq_password: str = "guest"
    rabbitmq_vhost: str = "/"
    
    # Queue Names
    request_queue: str = "matching.request.queue"
    response_queue: str = "matching.response.queue"
    exchange_name: str = "matching.exchange"
    request_routing_key: str = "matching.request"
    response_routing_key: str = "matching.response"
    
    # Matching Algorithm Configuration
    algorithm_type: str = "weighted"  # "weighted" or "chatgpt"
    weight_major_match: int = 50
    weight_career_overlap: int = 30
    weight_request_type: int = 20
    weight_company_tier: int = 10
    minimum_threshold: int = 20
    
    # Top Tier Companies
    top_tier_companies: list[str] = [
        "Google", "Meta", "Amazon", "Apple", "Microsoft",
        "Netflix", "Tesla", "OpenAI", "Anthropic"
    ]
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()