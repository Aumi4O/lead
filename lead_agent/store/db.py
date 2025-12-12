from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    func,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from lead_agent.connectors.base import LeadSignal
from lead_agent.scorer.scorer import ScoreResult
from lead_agent.utils.env import get_settings

Base = declarative_base()


class Prospect(Base):
    __tablename__ = "prospects"
    __table_args__ = (UniqueConstraint("platform", "external_id", name="uq_platform_external"),)

    id = Column(Integer, primary_key=True)
    platform = Column(String(32), nullable=False)
    external_id = Column(String(255), nullable=False)
    author = Column(String(255))
    content = Column(Text)
    url = Column(Text)
    posted_at = Column(DateTime(timezone=True), nullable=False)
    score = Column(Float, default=0)
    reasons = Column(JSON, default=list)
    matched_brands = Column(JSON, default=list)
    matched_categories = Column(JSON, default=list)
    contacted = Column(Boolean, default=False)
    contacted_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    raw_metadata = Column(JSON, default=dict)


class Store:
    def __init__(self, database_url: Optional[str] = None):
        settings = get_settings()
        self.database_url = database_url or settings.database_url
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

    def upsert_prospect(self, signal: LeadSignal, score_result: ScoreResult) -> Prospect:
        with self.session() as session:
            prospect = self._find(session, signal.platform, signal.external_id)
            if prospect:
                prospect.content = signal.content
                prospect.url = signal.url
                prospect.posted_at = signal.posted_at
                prospect.score = score_result.score
                prospect.reasons = score_result.reasons
                prospect.matched_brands = score_result.matched_brands
                prospect.matched_categories = score_result.matched_categories
                prospect.raw_metadata = signal.metadata
            else:
                prospect = Prospect(
                    platform=signal.platform,
                    external_id=signal.external_id,
                    author=signal.author,
                    content=signal.content,
                    url=signal.url,
                    posted_at=signal.posted_at,
                    score=score_result.score,
                    reasons=score_result.reasons,
                    matched_brands=score_result.matched_brands,
                    matched_categories=score_result.matched_categories,
                    raw_metadata=signal.metadata,
                )
                session.add(prospect)
            return prospect

    def _find(self, session: Session, platform: str, external_id: str) -> Optional[Prospect]:
        stmt = select(Prospect).where(
            Prospect.platform == platform,
            Prospect.external_id == external_id,
        )
        return session.execute(stmt).scalar_one_or_none()

    def mark_contacted(self, prospect_id: int) -> None:
        with self.session() as session:
            prospect = session.get(Prospect, prospect_id)
            if not prospect:
                return
            prospect.contacted = True
            prospect.contacted_at = datetime.now(timezone.utc)

    def stats(self) -> Dict[str, int]:
        with self.session() as session:
            total = session.scalar(select(func.count()).select_from(Prospect)) or 0
            contacted = (
                session.scalar(select(func.count()).where(Prospect.contacted.is_(True))) or 0
            )
        return {"total": total, "contacted": contacted}

    def fetch_top_prospects(
        self,
        limit: int = 50,
        min_score: float = 0,
        include_contacted: bool = False,
    ) -> List[Prospect]:
        with self.session() as session:
            stmt = select(Prospect).where(Prospect.score >= min_score)
            if not include_contacted:
                stmt = stmt.where(Prospect.contacted.is_(False))
            stmt = stmt.order_by(Prospect.score.desc(), Prospect.posted_at.desc()).limit(limit)
            return list(session.execute(stmt).scalars())

    def recent_activity(self, hours: int = 72) -> List[Prospect]:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        with self.session() as session:
            stmt = (
                select(Prospect)
                .where(Prospect.posted_at >= cutoff)
                .order_by(Prospect.posted_at.desc())
            )
            return list(session.execute(stmt).scalars())

