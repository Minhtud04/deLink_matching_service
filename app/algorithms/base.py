from abc import ABC, abstractmethod
from typing import List
from app.models import (
    RequestDTO, AlumniDTO, MatchDTO, UnmatchedRequestDTO
)

class MatchingAlgorithm(ABC):
    """
    Abstract base class for matching algorithms
    Allows easy swapping between different matching strategies
    """
    
    @abstractmethod
    def match(
        self, 
        requests: List[RequestDTO], 
        alumni: List[AlumniDTO]
    ) -> tuple[List[MatchDTO], List[UnmatchedRequestDTO]]:
        """
        Match students with alumni
        
        Args:
            requests: List of pending student requests
            alumni: List of available alumni
            
        Returns:
            Tuple of (matches, unmatched_requests)
        """
        pass