from alembic import context
from app.core.config import load_settings
from app.database.connection import create_db_engine
from app.models import Base

settings = load_settings()

if context.is_offline_mode():
    context.configure(
        url=settings.postgres,
        target_metadata=Base.metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_db_engine(settings)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
