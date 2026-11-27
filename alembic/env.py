from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# আমাদের প্রজেক্টের কনফিগারেশন ও সব মডেল ইমপোর্ট করা হলো
from app.config import DATABASE_URL
from app.Models import Base

# Alembic Config অবজেক্ট
config = context.config

# app/config.py থেকে পাওয়া আসল PostgreSQL URL সেট করা হলো
config.set_main_option("sqlalchemy.url", DATABASE_URL)

# লগিং কনফিগারেশন
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Autogenerate-এর জন্য আমাদের ৭টি মডেলের MetaData যুক্ত করা হলো
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Offline মোডে মাইগ্রেশন রান করে।"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Online মোডে সরাসরি PostgreSQL ডাটাবেসে মাইগ্রেশন রান করে।"""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()