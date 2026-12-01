"""数据库连接与建表。SQLAlchemy 抽象，避免写 SQLite 专属 SQL。"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


_connect_args = (
    {"check_same_thread": False, "timeout": 15}
    if settings.database_url.startswith("sqlite")
    else {}
)

engine = create_engine(settings.database_url, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

if settings.database_url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        """SQLite 默认不校验外键；同时开启 WAL 以支撑后台线程读写。"""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_columns() -> None:
    """轻量列迁移：create_all 不会给已存在的表加列，这里补齐新增字段。"""
    inspector = inspect(engine)
    if "asset_tasks" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("asset_tasks")}
    if "provider_task_id" not in existing:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE asset_tasks ADD COLUMN provider_task_id VARCHAR(128)"))


def init_db() -> None:
    """导入模型后建表，并补齐后加字段。"""
    from app import models  # noqa: F401  确保模型注册到 Base.metadata

    Base.metadata.create_all(bind=engine)
    _ensure_columns()
