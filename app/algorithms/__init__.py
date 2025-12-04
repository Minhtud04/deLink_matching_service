from app.algorithms.base import MatchingAlgorithm
from app.algorithms.weighted import WeightedMatchingAlgorithm
from app.algorithms.chatgpt import ChatGPTMatchingAlgorithm
from app.config import get_settings

def get_matching_algorithm() -> MatchingAlgorithm:
    """
    Factory function to get the configured matching algorithm
    Allows easy swapping via config
    """
    settings = get_settings()
    
    if settings.algorithm_type == "weighted":
        return WeightedMatchingAlgorithm()
    elif settings.algorithm_type == "chatgpt":
        return ChatGPTMatchingAlgorithm()
    else:
        raise ValueError(f"Unknown algorithm type: {settings.algorithm_type}")