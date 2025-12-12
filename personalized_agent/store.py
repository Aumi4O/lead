from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Optional

from sqlalchemy import JSON, Column, DateTime, Integer, String, Text, create_engine, func, select
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from lead_agent.utils.env import get_settings

Base = declarative_base()


class OptIn(Base):
    __tablename__ = "opt_ins"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(254), nullable=False)
    brand_focus = Column(String(120))
    categories = Column(JSON, default=list)
    budget = Column(String(120))
    preferences = Column(Text)
    status = Column(String(32), default="new")
    curated_offers = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())


class PersonalizedStore:
    def __init__(self, database_url: Optional[str] = None):
        settings = get_settings()
        self.database_url = database_url or settings.personalized_agent_db
        if self.database_url.startswith("sqlite:///"):
            path = self.database_url.replace("sqlite:///", "", 1)
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(self.database_url, future=True)
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False, future=True)
        Base.metadata.create_all(self.engine)

    @contextmanager
    def session(self) -> Iterable[Session]:
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def create_opt_in(self, payload: dict) -> OptIn:
        with self.session() as session:
            record = OptIn(**payload)
            session.add(record)
            session.flush()
            return record

    def update_offers(self, opt_in_id: int, offers: List[dict], status: str = "curated") -> None:
        with self.session() as session:
            record = session.get(OptIn, opt_in_id)
            if not record:
                return
            record.curated_offers = offers
            record.status = status

    def list_opt_ins(self, limit: int = 20) -> List[OptIn]:
        with self.session() as session:
            stmt = select(OptIn).order_by(OptIn.created_at.desc()).limit(limit)
            return list(session.execute(stmt).scalars())

    def mark_handoff(self, opt_in_id: int) -> None:
        with self.session() as session:
            record = session.get(OptIn, opt_in_id)
            if not record:
                return
            record.status = "handed_off"
            record.updated_at = datetime.now(timezone.utc)


