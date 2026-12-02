"""
Shared Core Database Exports
Re-exports the primary SQLAlchemy engine, Base, SessionLocal, and get_db dependency.
"""
from ..database.connection import Base, engine, SessionLocal, get_db

__all__ = ["Base", "engine", "SessionLocal", "get_db"]
