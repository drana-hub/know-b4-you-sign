"""Database plumbing: how we connect, and how each request gets a "session".

NEW TO PYTHON / DATABASES? The vocabulary here:
  - ENGINE: the thing that actually knows how to talk to Postgres, and keeps a
    small pool of reusable connections open. You create it once for the whole app.
  - SESSION: a short-lived "workspace" for one unit of work (one web request).
    You make changes through a session and then `commit` to save them.
  - `Base`: a parent class. Every table class (in models.py) inherits from it, and
    SQLAlchemy collects them all under `Base.metadata` (used by Alembic).
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from .config import settings

# Create the engine (the connection pool) from our async database URL.
#   - echo=False: don't print every SQL statement. Set it to True if you want to
#     SEE the SQL the ORM generates — great for learning.
#   - pool_pre_ping=True: quietly check a connection is still alive before using
#     it (Neon closes idle connections, so this avoids surprise errors).
engine = create_async_engine(
    settings.async_database_url,
    connect_args=settings.asyncpg_connect_args,
    echo=False,
    pool_pre_ping=True,
)

# A "factory" that produces new sessions when we ask for one.
# expire_on_commit=False keeps the objects usable after we commit.
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


# Our table classes will inherit from this. It carries the shared SQLAlchemy
# machinery and the registry of all tables.
class Base(DeclarativeBase):
    pass


# This function hands a fresh session to each web request and guarantees it gets
# closed afterwards. FastAPI calls it for us (via `Depends(get_session)` in main.py).
#
# `async with SessionLocal() as session:` opens a session and automatically
# closes it when the block ends. `yield session` hands the session out to the
# route; after the route finishes, the code resumes here and the session closes.
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session
