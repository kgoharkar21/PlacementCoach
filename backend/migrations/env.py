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
elif "connection" in context.config.attributes:
    # The staging entry point owns the migration, drift check and grants transaction.
    context.configure(
        connection=context.config.attributes["connection"],
        target_metadata=Base.metadata,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_db_engine(settings)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                # Extension installation and table rewrites can exceed the HTTP probe budget.
                connection.exec_driver_sql("SET LOCAL statement_timeout = '120s'")
                connection.exec_driver_sql("SET LOCAL lock_timeout = '10s'")
                context.run_migrations()
    finally:
        engine.dispose()
