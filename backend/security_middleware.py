from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from datetime import datetime, timedelta
from collections import defaultdict
import re
import html
import logging

logger = logging.getLogger(__name__)

# Rate limiting storage
rate_limit_storage = defaultdict(list)

class SecurityMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, rate_limit_requests=100, rate_limit_window=60):
        super().__init__(app)
        self.rate_limit_requests = rate_limit_requests
        self.rate_limit_window = rate_limit_window

    async def dispatch(self, request: Request, call_next):
        # Add security headers
        response = await call_next(request)
        
        # Security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:;"
        
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests=100, window_seconds=60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    async def dispatch(self, request: Request, call_next):
        # Get client IP
        client_ip = request.client.host
        
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/api/"]:
            return await call_next(request)
        
        # Get current timestamp
        now = datetime.now()
        
        # Clean old requests
        cutoff_time = now - timedelta(seconds=self.window_seconds)
        rate_limit_storage[client_ip] = [
            req_time for req_time in rate_limit_storage[client_ip]
            if req_time > cutoff_time
        ]
        
        # Check rate limit
        if len(rate_limit_storage[client_ip]) >= self.max_requests:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Too many requests. Please try again later.",
                    "retry_after": self.window_seconds
                }
            )
        
        # Add current request
        rate_limit_storage[client_ip].append(now)
        
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers['X-RateLimit-Limit'] = str(self.max_requests)
        response.headers['X-RateLimit-Remaining'] = str(
            self.max_requests - len(rate_limit_storage[client_ip])
        )
        response.headers['X-RateLimit-Reset'] = str(
            int((now + timedelta(seconds=self.window_seconds)).timestamp())
        )
        
        return response

class InputSanitizationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Skip for non-JSON requests
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                if "application/json" in request.headers.get("content-type", ""):
                    body = await request.body()
                    # Request body is already consumed, recreate request
                    pass
            except Exception as e:
                logger.error(f"Error in input sanitization: {e}")
        
        response = await call_next(request)
        return response

def sanitize_string(input_str: str) -> str:
    """
    Sanitize input strings to prevent XSS attacks
    """
    if not isinstance(input_str, str):
        return input_str
    
    # HTML escape
    sanitized = html.escape(input_str)
    
    # Remove any script tags
    sanitized = re.sub(r'<script[^>]*>.*?</script>', '', sanitized, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove javascript: protocols
    sanitized = re.sub(r'javascript:', '', sanitized, flags=re.IGNORECASE)
    
    # Remove on* event handlers
    sanitized = re.sub(r'\s*on\w+\s*=', '', sanitized, flags=re.IGNORECASE)
    
    return sanitized

def validate_email(email: str) -> bool:
    """
    Validate email format
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validate password strength
    Returns (is_valid, message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least one number"
    
    return True, "Password is strong"

def check_sql_injection(input_str: str) -> bool:
    """
    Check for potential SQL injection patterns
    """
    sql_patterns = [
        r"('|(\-\-)|(;)|(\|\|)|(\*)|(<)|(>)|(\^)|(\[)|(\])|(\{)|(\})|(%)|(=))",
        r"(union.*select)|(select.*from)|(insert.*into)|(delete.*from)|(drop.*table)",
        r"(update.*set)|(exec\s)|(execute\s)|(script)"
    ]
    
    for pattern in sql_patterns:
        if re.search(pattern, input_str, re.IGNORECASE):
            return True
    
    return False
