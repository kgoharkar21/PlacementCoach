from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Metadata registry for future Alembic migrations."""
