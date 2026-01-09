import os


class Settings:
    def __init__(self) -> None:
        # Read configuration from environment variables with defaults.
        self.app_name = os.getenv("APP_NAME", "orders-service")
        self.app_version = os.getenv("APP_VERSION", "0.1.0")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./app.db")
        self.inventory_url = os.getenv("INVENTORY_URL", "http://localhost:9000")
        self.inventory_retry_attempts = int(os.getenv("INVENTORY_RETRY_ATTEMPTS", "2"))
        self.inventory_retry_base_delay = float(
            os.getenv("INVENTORY_RETRY_BASE_DELAY", "0.1")
        )
        self.log_level = os.getenv("LOG_LEVEL", "info")
        self.jwt_secret = os.getenv("JWT_SECRET", "")
        self.jwt_issuer = os.getenv("JWT_ISSUER", "")
        self.jwt_audience = os.getenv("JWT_AUDIENCE", "")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        self.cors_origins = os.getenv("CORS_ORIGINS", "")
        self.rate_limit_max = int(os.getenv("RATE_LIMIT_MAX", "60"))
        self.rate_limit_window = int(os.getenv("RATE_LIMIT_WINDOW", "60"))


# Single settings instance used across the app.
settings = Settings()
