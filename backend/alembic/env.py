from logging.config import fileConfig

from sqlalchemy import create_engine, pool

from alembic import context
from app.config import settings
from app.database.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Use psycopg 3 (installed) instead of SQLAlchemy's default psycopg2 driver for postgresql://.
# Not passed through config.set_main_option because ConfigParser chokes on % in encoded passwords.
DATABASE_URL = settings.DATABASE_URL.replace(
    "postgresql://", "postgresql+psycopg://", 1
)


def include_object(obj, name, type_, reflected, compare_to) -> bool:
    # FKs into Supabase's auth schema (profiles -> auth.users) live only in migrations.
    if type_ == "foreign_key_constraint" and reflected:
        return obj.referred_table.schema != "auth"
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(DATABASE_URL, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
