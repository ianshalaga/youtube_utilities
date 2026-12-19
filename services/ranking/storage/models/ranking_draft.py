from sqlalchemy import Column, DateTime, JSON, String, func

from services.ranking.storage.base import Base


class RankingDraft(Base):
    """Borrador persistente de una carga humana, previo a su publicación."""

    __tablename__ = "ranking_drafts"

    id = Column(String(32), primary_key=True)
    title = Column(String(200), nullable=False)
    payload = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.current_timestamp())
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
