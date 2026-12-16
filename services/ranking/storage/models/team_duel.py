from sqlalchemy import (
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from services.ranking.storage.base import Base
from services.ranking.storage.mixins import WithCode


class TeamDuel(Base, WithCode):
    """Un enfrentamiento entre equipos compuesto por duelos de jugadores."""

    __tablename__ = "team_duels"

    __table_args__ = (
        Index("ix_team_duels_code", "code"),
        Index("ix_team_duels_event_id", "event_id"),
        Index("ix_team_duels_winner_team_id", "winner_team_id"),
        UniqueConstraint(
            "event_id",
            "sequence_number",
            name="uq_team_duel_event_sequence",
        ),
    )

    id = Column(Integer, primary_key=True)
    event_id = Column(
        Integer,
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
    )
    duel_type_id = Column(
        Integer,
        ForeignKey("duel_types.id", ondelete="RESTRICT"),
        nullable=False,
    )
    winner_team_id = Column(
        Integer,
        ForeignKey("teams.id", ondelete="RESTRICT"),
        nullable=True,
    )
    sequence_number = Column(Integer, nullable=False)
    video_url = Column(String, nullable=True)

    event = relationship("Event", back_populates="team_duels")
    duel_type = relationship("DuelType")
    winner_team = relationship("Team")
    participants = relationship(
        "TeamDuelParticipant",
        back_populates="team_duel",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    duels = relationship("Duel", back_populates="team_duel")
