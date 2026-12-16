from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from services.ranking.storage.base import Base


class TeamDuelParticipant(Base):
    """Un equipo y su lado dentro de un duelo de equipos."""

    __tablename__ = "team_duel_participants"

    __table_args__ = (
        Index("ix_team_duel_participants_team_duel_id", "team_duel_id"),
        Index("ix_team_duel_participants_team_id", "team_id"),
        UniqueConstraint(
            "team_duel_id",
            "team_id",
            name="uq_team_duel_participant_team",
        ),
        UniqueConstraint(
            "team_duel_id",
            "position",
            name="uq_team_duel_participant_position",
        ),
        CheckConstraint(
            "position IN (1, 2)",
            name="ck_team_duel_participant_position_range",
        ),
    )

    id = Column(Integer, primary_key=True)
    team_duel_id = Column(
        Integer,
        ForeignKey("team_duels.id", ondelete="CASCADE"),
        nullable=False,
    )
    team_id = Column(
        Integer,
        ForeignKey("teams.id", ondelete="RESTRICT"),
        nullable=False,
    )
    position = Column(Integer, nullable=False)

    team_duel = relationship("TeamDuel", back_populates="participants")
    team = relationship("Team")
    duel_participants = relationship(
        "DuelParticipant",
        back_populates="team_duel_participant",
    )
