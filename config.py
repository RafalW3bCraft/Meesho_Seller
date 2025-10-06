import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    MEESHO_API_BASE_URL_TEST: str = "https://merchant.meeshotest.in"
    MEESHO_API_BASE_URL_PROD: str = "https://merchant.meesho.com"
    MEESHO_API_TIMEOUT: int = int(os.getenv("MEESHO_API_TIMEOUT", "30"))
    MEESHO_USE_PRODUCTION: bool = os.getenv("MEESHO_USE_PRODUCTION", "false").lower() == "true"

    SESSION_SECRET: str = os.getenv("SESSION_SECRET", "")

    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
    
    TIMEZONE: str = "Asia/Kolkata"
    DEFAULT_CURRENCY: str = "INR"

    def __post_init__(self):
        if not self.BOT_TOKEN:
            raise ValueError("BOT_TOKEN environment variable is required")

        if not self.DATABASE_URL:
            raise ValueError("DATABASE_URL environment variable is required")


config = Config()
