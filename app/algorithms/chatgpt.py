from typing import List
from app.algorithms.base import MatchingAlgorithm
from app.models import RequestDTO, AlumniDTO, MatchDTO, UnmatchedRequestDTO
import logging

logger = logging.getLogger(__name__)

class ChatGPTMatchingAlgorithm(MatchingAlgorithm):
    """
    Future: Use ChatGPT API for intelligent matching
    Could analyze profiles more deeply, consider soft skills, etc.
    """
    
    def match(
        self, 
        requests: List[RequestDTO], 
        alumni: List[AlumniDTO]
    ) -> tuple[List[MatchDTO], List[UnmatchedRequestDTO]]:
        
        logger.warning("ChatGPT matching not implemented yet - falling back to weighted algorithm")
        
        # TODO: Implement ChatGPT API integration
        # 1. Format requests and alumni as prompt
        # 2. Call ChatGPT API for matching suggestions
        # 3. Parse response and create matches
        
        # For now, raise not implemented
        raise NotImplementedError("ChatGPT matching algorithm not yet implemented")