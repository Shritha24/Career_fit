from typing import Dict, Any, Optional

class AIBaseException(Exception):
    """Base exception for all AI provider integration failures."""
    def __init__(self, message: str, status_code: int = 500, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}

class AIUnconfiguredError(AIBaseException):
    """Raised when required AI API credentials are not configured."""
    def __init__(self, message: str = "AI Provider is not configured. Please set API credentials in .env."):
        super().__init__(message, status_code=503)

class AIAuthenticationError(AIBaseException):
    """Raised when AI API key is invalid or rejected (HTTP 401)."""
    def __init__(self, message: str = "AI Provider authentication failed. Check API credentials."):
        super().__init__(message, status_code=502)

class AIRateLimitError(AIBaseException):
    """Raised when AI provider rate limits are exceeded (HTTP 429)."""
    def __init__(self, message: str = "AI Provider rate limit exceeded. Please retry after some time."):
        super().__init__(message, status_code=502)

class AITimeoutError(AIBaseException):
    """Raised when AI request times out."""
    def __init__(self, message: str = "AI Provider request timed out."):
        super().__init__(message, status_code=504)

class AIProviderError(AIBaseException):
    """Raised when AI provider returns 5xx or server errors."""
    def __init__(self, message: str = "AI Provider is temporarily unavailable."):
        super().__init__(message, status_code=502)

class AIInvalidResponseError(AIBaseException):
    """Raised when AI provider returns malformed JSON or fails Pydantic schema validation."""
    def __init__(self, message: str = "AI Provider returned an invalid or unparseable structured response.", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=422, details=details)

class AIModelNotFoundError(AIBaseException):
    """Raised when the specified model identifier is not available on the provider account."""
    def __init__(self, message: str = "Specified AI model is not available on the provider account.", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status_code=502, details=details)
