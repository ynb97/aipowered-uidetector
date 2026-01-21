"""Application configuration and environment variables."""

import os

class Settings:
    """Application settings loaded from environment variables."""
    
    def __init__(self):
        from dotenv import load_dotenv
        load_dotenv()
        
        self.ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
        self.BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:5000")
        self.MODEL_NAME: str = os.getenv("MODEL_NAME", "claude-3-5-sonnet-20241022")
        self.MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "2000"))
        self.DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
        
        if not self.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")


settings = Settings()
