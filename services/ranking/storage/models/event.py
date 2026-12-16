from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Index, UniqueConstraint
from sqlalchemy.orm import relationship

from services.ranking.storage.base import Base
from services.ranking.storage.mixins import WithCode


class Event(Base, WithCode):
    __tablename__ = "events"

    __table_args__ = (
        Index("ix_events_code", "code"),
        Index("ix_events_season_id", "season_id"),
        Index("ix_events_game_version_platform_id", "game_version_platform_id"),
        Index("ix_events_event_date", "event_date"),
        UniqueConstraint("season_id", "sequence_number",
                         name="uq_event_season_sequence")
    )

    id = Column(Integer, primary_key=True)

    # Foreign Keys
    season_id = Column(
        Integer,
        ForeignKey("seasons.id", ondelete="CASCADE"),
        nullable=False
    )

    region_id = Column(
        Integer,
        ForeignKey("regions.id", ondelete="RESTRICT"),
        nullable=False
    )

    event_type_id = Column(
        Integer,
        ForeignKey("event_types.id", ondelete="RESTRICT"),
        nullable=False
    )

    game_version_platform_id = Column(
        Integer,
        ForeignKey("game_version_platforms.id", ondelete="CASCADE"),
        nullable=False
    )

    # Fields
    name = Column(String, nullable=False)
    event_date = Column(DateTime, nullable=False)
    sequence_number = Column(Integer, nullable=False)
    brackets_url = Column(String, nullable=True)
    playlist_url = Column(String, nullable=True)

    # Relationships
    season = relationship("Season", back_populates="events")
    region = relationship("Region")
    event_type = relationship("EventType")

    game_version_platform = relationship(
        "GameVersionPlatform",
        back_populates="events"
    )

    duels = relationship(
        "Duel",
        back_populates="event",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    team_duels = relationship(
        "TeamDuel",
        back_populates="event",
        cascade="all, delete-orphan",
        passive_deletes=True
    )
