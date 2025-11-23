"""Configuration management using Pydantic Settings"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Google AI SDK
    google_api_key: str
    
    # Airtable
    airtable_api_key: str
    airtable_base_id: str
    
    # WhatsApp - Meta
    meta_access_token: str
    meta_phone_number_id: str
    
    # WhatsApp - Twilio (optional)
    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    twilio_whatsapp_number: str | None = None
    
    # Business Hours (SAST)
    business_hours_start: int = 8
    business_hours_end: int = 19
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    environment: str = "development"
    
    # Optional: Google Sheets
    google_sheets_credentials_path: str | None = None
    
    # Optional: Email (SendGrid)
    sendgrid_api_key: str | None = None
    
    # Optional: SMS (Twilio)
    twilio_sms_number: str | None = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()

