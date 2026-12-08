from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey,Boolean,Float,CheckConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB

from app.database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(255), nullable=True)

    video_id = Column(String(50), nullable=True)

    # Stores the rolling summary of this conversation
    summary = Column(Text, nullable=True)

    # Tracks the last message included in the rolling summary
    summary_through_message_id = Column(Integer, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)

    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False
    )

    role = Column(String(20), nullable=False)

    content = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    conversation = relationship(
        "Conversation",
        back_populates="messages"
    )

class EvaluationSettings(Base):
    __tablename__ = "evaluation_settings"

    __table_args__ = (
        CheckConstraint(
            "id = 1",
            name="ck_evaluation_settings_singleton"
        ),   #The check constraint prevents another settings row with an ID other than 1.
    )

    id = Column(Integer, primary_key=True, default=1)

    online_evaluation_enabled = Column(
        Boolean,
        nullable=False,
        default=False
    )

    faithfulness_enabled = Column(
        Boolean,
        nullable=False,
        default=True
    )

    answer_relevance_enabled = Column(
        Boolean,
        nullable=False,
        default=True
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )
    
class AnswerEvaluation(Base):
    __tablename__ = "answer_evaluations"

    __table_args__ = (
        CheckConstraint(
            "faithfulness_score IS NULL OR "
            "(faithfulness_score >= 0 AND faithfulness_score <= 1)",
            name="ck_faithfulness_score_range"
        ),
        CheckConstraint(
            "answer_relevance_score IS NULL OR "
            "(answer_relevance_score >= 0 AND answer_relevance_score <= 1)",
            name="ck_answer_relevance_score_range"
        ),
        CheckConstraint(
            "faithfulness_status IN "
            "('pending', 'running', 'completed', 'failed', 'skipped')",
            name="ck_faithfulness_status"
        ),
        CheckConstraint(
            "relevance_status IN "
            "('pending', 'running', 'completed', 'failed', 'skipped')",
            name="ck_relevance_status"
        ),
    )

    id = Column(Integer, primary_key=True)

    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    user_message_id = Column(
        Integer,
        ForeignKey("messages.id", ondelete="CASCADE"), #ondelete="CASCADE" MEANS deleting the referenced conversation also deletes its evaluation records.
        nullable=False
    )

    assistant_message_id = Column(
        Integer,
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )

    faithfulness_score = Column(Float, nullable=True)

    answer_relevance_score = Column(Float, nullable=True)

    faithfulness_status = Column(
        String(20),
        nullable=False,
        default="pending"
    )

    relevance_status = Column(
        String(20),
        nullable=False,
        default="pending"
    )

    faithfulness_details = Column(JSONB, nullable=True)

    relevance_details = Column(JSONB, nullable=True)

    evaluation_snapshot = Column(JSONB, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )
    
    
      



    
