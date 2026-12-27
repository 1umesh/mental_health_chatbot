from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from datetime import datetime
from sqlalchemy import BigInteger, ForeignKey, Index, String, Boolean ,Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import  Mapped, mapped_column, relationship
from database import base


class User(base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(String, nullable=False)

    email = Column(String, unique=True, index=True, nullable=False)

    hashed_password = Column(String, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Telegram_User(base):
    __tablename__ = "Telegram_users"

    # id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, primary_key=True)
    first_name: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    # rolling summary of everything so far
    summary: Mapped[str | None] = mapped_column(Text)
    summary_updated_at: Mapped[datetime | None]
    msgs_since_summary: Mapped[int] = mapped_column(default=0)

    memories: Mapped[list["Memory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    messages: Mapped[list["Message"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Memory(base):
    """Long-term memory: one small fact per row."""
    __tablename__ = "memories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(
        ForeignKey("Telegram_users.telegram_id", ondelete="CASCADE"), index=True
    )
    category: Mapped[str | None] = mapped_column(String(50))  # family, work, goals...
    content: Mapped[str] = mapped_column(Text)
    extra: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["Telegram_User"] = relationship(back_populates="memories")


class Message(base):
    """All-time history (optional archive of every message)."""
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(
        ForeignKey("Telegram_users.telegram_id", ondelete="CASCADE")
    )
    role: Mapped[str] = mapped_column(String(10))  # "user" | "bot"
    text: Mapped[str] = mapped_column(Text)        # encrypt this if you can
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    user: Mapped["Telegram_User"] = relationship(back_populates="messages")

    __table_args__ = (Index("ix_messages_user_created", "telegram_id", "created_at"),)




class Episode(base):
    __tablename__ = "episodes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(
        ForeignKey("Telegram_users.telegram_id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    digest: Mapped[str] = mapped_column(Text)
    mood_estimate: Mapped[int | None]
    themes: Mapped[list] = mapped_column(JSONB, default=list)
    areas: Mapped[dict] = mapped_column(JSONB, default=dict)     # {"sleep": "present", ...}
    quotes: Mapped[list] = mapped_column(JSONB, default=list)
    risk_flag: Mapped[bool] = mapped_column(Boolean, default=False)