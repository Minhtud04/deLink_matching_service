from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Set, Any
from datetime import datetime
from uuid import UUID

class RequestDTO(BaseModel):
    requestId: UUID
    studentId: UUID
    studentName: str
    studentEmail: str
    requestType: str
    message: str
    resumeS3Key: Optional[str] = None
    createdAt: datetime
    studentMajor: str
    studentGradYear: int
    studentCareerInterests: Set[str]

    @field_validator('createdAt', mode='before')
    @classmethod
    def validate_created_at(cls, v: Any) -> datetime:
        """Apply the list-to-datetime converter."""
        return convert_list_to_datetime(v)

class AlumniDTO(BaseModel):
    alumniId: UUID
    name: str
    email: str
    major: str
    gradYear: int
    aboutMe: str
    currentCompany: str
    jobTitle: str
    linkedinUrl: str
    fieldsOfExpertise: Set[str]
    willingnessToHelp: Set[str]

class MatchingRequestMessage(BaseModel):
    batchId: str
    timestamp: datetime
    pendingRequests: List[RequestDTO]
    availableAlumni: List[AlumniDTO]

    
    @field_validator('timestamp', mode='before')
    @classmethod
    def validate_timestamp(cls, v: Any) -> datetime:
        """Apply the list-to-datetime converter."""
        return convert_list_to_datetime(v)

class MatchDTO(BaseModel):
    requestId: UUID
    studentId: UUID
    alumniId: UUID
    compatibilityScore: int
    matchReason: str
    matchedAt: datetime

    @field_validator('matchedAt', mode='before')
    @classmethod
    def validate_matched_at(cls, v: Any) -> datetime:
        """Apply the list-to-datetime converter."""
        return convert_list_to_datetime(v)

class UnmatchedRequestDTO(BaseModel):
    requestId: UUID
    reason: str

class MatchingResultMessage(BaseModel):
    batchId: str
    timestamp: datetime
    matches: List[MatchDTO]
    unmatchedRequests: List[UnmatchedRequestDTO]

    @field_validator('timestamp', mode='before')
    @classmethod
    def validate_timestamp(cls, v: Any) -> datetime:
        """Apply the list-to-datetime converter."""
        return convert_list_to_datetime(v)


def convert_list_to_datetime(v: Any) -> datetime:
    """
    Validator function to convert a list of datetime components
    (Year, Month, Day, H, M, S, Nanoseconds) into a datetime object.
    
    This is necessary to parse the default JSON format for 
    Java's LocalDateTime from Jackson.
    """
    # Check if the input is the list format we expect
    if isinstance(v, list) and len(v) == 7:
        try:
            # The 7th item is nanoseconds, convert to microseconds
            nanoseconds = v[6]
            microseconds = nanoseconds // 1000
            
            # Create the datetime object from the list components
            return datetime(
                year=v[0],
                month=v[1],
                day=v[2],
                hour=v[3],
                minute=v[4],
                second=v[5],
                microsecond=microseconds
            )
        except Exception as e:
            # If conversion fails, raise a clear error
            raise ValueError(f"Could not convert list {v} to datetime: {e}")
    
    # If it's not our special list (e.g., already a datetime or an ISO string),
    # return it and let Pydantic's default validation handle it.
    return v

if __name__ == "__main__":
    # This test data mimics your error log and model structure
    test_data = {
        "batchId": "913f2c4b-50c5-4d5e-8ab8-1fdc99354b4e",
        "timestamp": [2025, 10, 28, 14, 0, 3, 370940884],
        "pendingRequests": [
            {
                "requestId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
                "studentId": "b2c3d4e5-f6a7-8901-2345-67890abcdef1",
                "studentName": "Test Student 1",
                "studentEmail": "student1@test.com",
                "requestType": "General",
                "message": "Hello",
                "createdAt": [2025, 10, 23, 17, 31, 23, 561420000], # The failing field
                "studentMajor": "CS",
                "studentGradYear": 2026,
                "studentCareerInterests": {"AI", "Web Dev"}
            },
            {
                "requestId": "c3d4e5f6-a7b8-9012-3456-7890abcdef12",
                "studentId": "d4e5f6a7-b8c9-0123-4567-890abcdef123",
                "studentName": "Test Student 2",
                "studentEmail": "student2@test.com",
                "requestType": "Resume",
                "message": "Review please",
                "createdAt": [2025, 10, 24, 17, 31, 23, 561420000], # The failing field
                "studentMajor": "Physics",
                "studentGradYear": 2027,
                "studentCareerInterests": {"Quantum", "Data"}
            }
        ],
        "availableAlumni": [] # Not relevant for this test
    }

    print("Attempting to validate data with corrected models...")
    try:
        # This is the line that was failing in your consumer
        request_message = MatchingRequestMessage(**test_data)
        
        print("\n--- Validation SUCCESSFUL! ---")
        print(f"Batch ID: {request_message.batchId}")
        print(f"Timestamp: {request_message.timestamp}")
        print(f"Type of Timestamp: {type(request_message.timestamp)}")
        print(f"First Request's CreatedAt: {request_message.pendingRequests[0].createdAt}")
        print(f"Type of CreatedAt: {type(request_message.pendingRequests[0].createdAt)}")

    except Exception as e:
        print("\n--- Validation FAILED (This should not happen now) ---")
        print(e)
