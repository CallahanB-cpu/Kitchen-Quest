"""Public package interface for the Kitchen Quest backend."""

from . import auth, config, database, gameplay_service, models, schemas, security
from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .main import app
from .security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)

target_metadata = Base.metadata

__all__ = [
    "app",
    "auth",
    "config",
    "database",
    "gameplay_service",
    "models",
    "schemas",
    "security",
    "settings",
    "Base",
    "SessionLocal",
    "engine",
    "get_db",
    "target_metadata",
    "create_access_token",
    "get_current_user",
    "require_admin",
    "hash_password",
    "verify_password",
]
