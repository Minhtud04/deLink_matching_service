from typing import List, Set
from datetime import datetime
from app.algorithms.base import MatchingAlgorithm
from app.models import RequestDTO, AlumniDTO, MatchDTO, UnmatchedRequestDTO
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)

class WeightedMatchingAlgorithm(MatchingAlgorithm):
    """
    Greedy weighted matching algorithm
    Same logic as Java implementation
    """
    
    def __init__(self):
        self.settings = get_settings()
        print("Initialized WeightedMatchingAlgorithm with settings:", self.settings)
    
    def match(
        self, 
        requests: List[RequestDTO], 
        alumni: List[AlumniDTO]
    ) -> tuple[List[MatchDTO], List[UnmatchedRequestDTO]]:
        
        logger.info(f"Starting weighted matching: {len(requests)} requests, {len(alumni)} alumni")
        
        matches: List[MatchDTO] = []
        unmatched: List[UnmatchedRequestDTO] = []
        
        # Track available alumni (will be removed as they're matched)
        available_alumni_ids = {a.alumniId for a in alumni}
        
        # Sort requests by creation time (FIFO)
        sorted_requests = sorted(requests, key=lambda r: r.createdAt)
        
        for request in sorted_requests:
            logger.debug(f"Processing request {request.requestId} from {request.studentName}")
            
            # Find best match
            best_match = self._find_best_match(
                request, 
                alumni, 
                available_alumni_ids
            )
            
            if best_match and best_match['score'] >= self.settings.minimum_threshold:
                # Create match
                match = MatchDTO(
                    requestId=request.requestId,
                    studentId=request.studentId,
                    alumniId=best_match['alumnus'].alumniId,
                    compatibilityScore=best_match['score'],
                    matchReason=best_match['reason'],
                    matchedAt=datetime.now()
                )
                matches.append(match)
                
                # Remove alumnus from available pool
                available_alumni_ids.remove(best_match['alumnus'].alumniId)
                
                logger.info(f"✓ Match: {request.studentName} -> {best_match['alumnus'].name} "
                           f"(Score: {best_match['score']}, Reason: {best_match['reason']})")
            else:
                # No suitable match
                reason = "No available alumni" if not best_match else \
                         f"Best score ({best_match['score']}) below threshold ({self.settings.minimum_threshold})"
                
                unmatched.append(UnmatchedRequestDTO(
                    requestId=request.requestId,
                    reason=reason
                ))
                
                logger.warning(f"✗ No match for request {request.requestId}: {reason}")
        
        logger.info(f"Matching complete: {len(matches)} matches, {len(unmatched)} unmatched")
        return matches, unmatched
    
    def _find_best_match(
        self, 
        request: RequestDTO, 
        all_alumni: List[AlumniDTO],
        available_alumni_ids: Set
    ) -> dict | None:
        """Find best matching alumnus for a request"""
        
        best_match = None
        highest_score = 0
        
        for alumnus in all_alumni:
            # Skip if already matched
            if alumnus.alumniId not in available_alumni_ids:
                continue
            
            # Calculate score
            score_result = self._calculate_score(request, alumnus)
            
            logger.debug(f"  {alumnus.name}: Score = {score_result['score']}")
            
            if score_result['score'] > highest_score:
                highest_score = score_result['score']
                best_match = {
                    'alumnus': alumnus,
                    'score': score_result['score'],
                    'reason': score_result['reason']
                }
        
        return best_match
    
    def _calculate_score(self, request: RequestDTO, alumnus: AlumniDTO) -> dict:
        """Calculate compatibility score"""
        
        total_score = 0
        reason_parts = []
        
        # 1. Major Match (50 points)
        if request.studentMajor.lower() == alumnus.major.lower():
            total_score += self.settings.weight_major_match
            reason_parts.append(f"Same major ({alumnus.major})")
        
        # 2. Career Interest Overlap (30 points per overlap)
        overlapping_interests = request.studentCareerInterests & alumnus.fieldsOfExpertise
        if overlapping_interests:
            interest_score = len(overlapping_interests) * self.settings.weight_career_overlap
            total_score += interest_score
            reason_parts.append(f"Shared interests: {', '.join(overlapping_interests)}")
        
        # 3. Request Type Match (20 points)
        if request.requestType in alumnus.willingnessToHelp:
            total_score += self.settings.weight_request_type
            request_type_display = request.requestType.replace('_', ' ').lower()
            reason_parts.append(f"Offers {request_type_display}")
        
        # 4. Company Tier Bonus (10 points)
        if any(company.lower() in alumnus.currentCompany.lower() 
               for company in self.settings.top_tier_companies):
            total_score += self.settings.weight_company_tier
            reason_parts.append(f"Works at {alumnus.currentCompany}")
        
        reason = "; ".join(reason_parts) if reason_parts else "No strong connections"
        
        return {
            'score': total_score,
            'reason': reason
        }