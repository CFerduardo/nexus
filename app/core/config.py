import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = "Nexus - Core Database Monitor"
    # Ponemos una conexion por defecto para evitar caídas
    DATABASE_URL: str = os.getenv(
        "NEXUS_DB_URL",
        "mssql+aioodbc://@localhost/NEXUS?driver=ODBC+Driver+18+for+SQL+Server&Trusted_Connection=yes&Encrypt=no"
    )
    # Configuración de Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 6379))

settings = Settings()