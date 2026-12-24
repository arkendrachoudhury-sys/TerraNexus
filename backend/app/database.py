from collections.abc import Generator

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Settings(BaseSettings):
    app_name: str = "TerraNexus API"
    cors_origins: str = "http://localhost:5173"
    database_url: str = "postgresql+psycopg://terranexus@localhost:5432/terranexus"
    jwt_secret: str = ""
    credential_master_key: str = ""
    credential_key_id: str = "default"
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")


settings = Settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
