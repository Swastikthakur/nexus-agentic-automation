import os
import uuid
from datetime import datetime, timezone
from sqlalchemy import create_engine, String, Text, Integer, Float, ForeignKey, UniqueConstraint, JSON, DateTime, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.types import TypeDecorator
from sqlalchemy.pool import NullPool
from pgvector.sqlalchemy import Vector

def uid():
    return str(uuid.uuid4())
def utc():
    return datetime.now(timezone.utc)

class EmbeddingType(TypeDecorator):
    impl = JSON
    cache_ok = True
    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(Vector(384) if dialect.name == "postgresql" else JSON())

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text)

class Workspace(Base):
    __tablename__ = "workspaces"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(120))

class Membership(Base):
    __tablename__ = "memberships"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(20), default="owner")

class SessionToken(Base):
    __tablename__ = "sessions"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    expires: Mapped[float] = mapped_column(Float)

class Workflow(Base):
    __tablename__ = "workflows"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    objective: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1)
    plan: Mapped[dict] = mapped_column(JSON, default=dict)

class WorkflowVersion(Base):
    __tablename__ = "workflow_versions"
    __table_args__ = (UniqueConstraint("workflow_id","version"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    objective: Mapped[str] = mapped_column(Text)
    plan: Mapped[dict] = mapped_column(JSON, default=dict)

class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (UniqueConstraint("workspace_id","idempotency_key"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.id"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(100))
    objective: Mapped[str] = mapped_column(Text, default="")
    lease_until: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(25), default="queued", index=True)
    plan: Mapped[dict] = mapped_column(JSON, default=dict)
    max_steps: Mapped[int] = mapped_column(Integer, default=24)
    max_tokens: Mapped[int] = mapped_column(Integer, default=6000)
    usage: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class StepRun(Base):
    __tablename__ = "execution_steps"
    __table_args__ = (UniqueConstraint("run_id","step_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    step_id: Mapped[str] = mapped_column(String(48))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    output: Mapped[dict] = mapped_column(JSON, default=dict)
    attempts: Mapped[int] = mapped_column(Integer, default=0)

class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (UniqueConstraint("run_id","step_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    step_id: Mapped[str] = mapped_column(String(48))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    proposal: Mapped[dict] = mapped_column(JSON)
    decided_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)

class Audit(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.id"), nullable=True,index=True)
    kind: Mapped[str] = mapped_column(String(64))
    detail: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc)

class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("workspace_id","name","version"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    version: Mapped[int] = mapped_column(Integer)
    digest: Mapped[str] = mapped_column(String(64))

class Chunk(Base):
    __tablename__ = "document_chunks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    ordinal: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list] = mapped_column(EmbeddingType())

class ProviderReservation(Base):
    __tablename__ = "provider_reservations"
    day: Mapped[str] = mapped_column(String(10),primary_key=True)
    slot: Mapped[int] = mapped_column(Integer,primary_key=True)
    run_id: Mapped[str] = mapped_column(String(36),unique=True)

class Effect(Base):
    __tablename__ = "synthetic_effects"
    __table_args__ = (UniqueConstraint("run_id","step_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"))
    step_id: Mapped[str] = mapped_column(String(48))
    tool: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict] = mapped_column(JSON)

def configure(url=None):
    global engine, Session
    url = url or os.getenv("DATABASE_URL", "sqlite:///nexus.db")
    if url.startswith("postgresql://"): url=url.replace("postgresql://","postgresql+psycopg://",1)
    if url.startswith("postgres://"): url=url.replace("postgres://","postgresql+psycopg://",1)
    is_sqlite=url.startswith("sqlite")
    serverless=os.getenv("NEXUS_REQUEST_WORKER")=="1" and not is_sqlite
    # Each warm serverless instance must release its database connection.
    # A per-instance QueuePool multiplies idle sessions across replicas and
    # can exhaust a small managed PostgreSQL pool.
    pool_options={"poolclass":NullPool} if serverless else {}
    connect_args={"check_same_thread":False} if is_sqlite else ({"prepare_threshold":None} if serverless else {})
    engine = create_engine(url, pool_pre_ping=not serverless, connect_args=connect_args, **pool_options)
    if url.startswith("sqlite"):
        @event.listens_for(engine,"connect")
        def enable_fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA journal_mode=WAL")
    Session = sessionmaker(engine, expire_on_commit=False)

def init_db():
    if engine.dialect.name=="postgresql":
        with engine.begin() as conn:
            if not conn.exec_driver_sql("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname='vector')").scalar():
                conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(engine)

def audit(db, workspace, run, kind, **detail):
    db.add(Audit(workspace_id=workspace,run_id=run,kind=kind,detail=detail))

configure()
