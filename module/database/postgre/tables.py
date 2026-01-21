from __future__ import annotations

from datetime import datetime
from typing import Any, Optional, List

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, declared_attr, mapped_column, relationship

from module.schema.feedback import (
    AccuracyFeedback,
    FluencyFeedback,
    PronunciationFeedback,
    DevelopmentFeedback,
    VocabularyFeedback,
)

from .database import Base
from module.schema.message import Message


# @as_declarative() + lớp Base
# @as_declarative() (SQLAlchemy) biến Base thành "declarative base" để mọi lớp con kế thừa Base có thể được ánh xạ ORM.
# __abstract__ = True: đánh dấu Base là lớp trừu tượng, không tạo bảng cho chính Base.
# @declared_attr def __tablename__(cls): tự động đặt tên bảng bằng tên lớp viết thường. Ví dụ lớp User → bảng user. Mọi lớp con không cần tự khai báo __tablename__.
class TableNameMixin:
    """Mixin để tự động tạo tên bảng từ tên class"""

    @declared_attr
    def __tablename__(self) -> str:
        return self.__name__.lower() + "s"


# 2) Lớp BareBaseModel(Base)
# Tiếp tục là lớp trừu tượng, đóng vai trò "base dùng chung" cho các bảng thực tế.
# Cung cấp sẵn các cột dùng chung:
# id: khóa chính tự tăng.
# created_at: mặc định thời điểm tạo bản ghi.
# updated_at: mặc định thời điểm tạo, và tự cập nhật khi record được update (onupdate=datetime.now).
# Nhờ thế, mọi model kế thừa BareBaseModel đều có sẵn id/timestamps.
class BareBaseModel(TableNameMixin, Base):
    __abstract__ = True

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )


# Định nghĩa các model theo thứ tự dependency để Alembic có thể detect đúng thứ tự
# 1. Auth (không có FK)
class Auth(BareBaseModel):
    email: Mapped[Optional[str]] = mapped_column(String, unique=True, index=True)
    hash_pass: Mapped[Optional[str]] = mapped_column(
        String, nullable=True
    )  # Nullable for OAuth users
    provider: Mapped[str] = mapped_column(
        String, default="email", index=True
    )  # email, google, etc.
    google_id: Mapped[Optional[str]] = mapped_column(
        String, nullable=True, index=True
    )  # Google user ID
    user: Mapped[Optional["User"]] = relationship(
        "User", back_populates="auth", uselist=False
    )


# 3. User (FK đến Auth)
class User(BareBaseModel):
    auth_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("auths.id", ondelete="SET NULL"), unique=True
    )
    fullname: Mapped[Optional[str]] = mapped_column(String)
    job: Mapped[Optional[str]] = mapped_column(String)
    age: Mapped[Optional[int]] = mapped_column(Integer)
    level: Mapped[Optional[str]] = mapped_column(String)
    goal: Mapped[Optional[Any]] = mapped_column(JSONB)
    auth: Mapped[Optional["Auth"]] = relationship("Auth", back_populates="user")
    sessions: Mapped[list["Session"]] = relationship("Session", back_populates="user")
    scenario: Mapped[list["Scenario"]] = relationship("Scenario", back_populates="user")
    notification_subscriptions: Mapped[list["NotificationSubscription"]] = relationship(
        "NotificationSubscription", back_populates="user"
    )
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification", back_populates="user"
    )


class ScenarioType(BareBaseModel):
    type_name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    scenarios: Mapped[list["Scenario"]] = relationship(
        "Scenario", back_populates="scenario_type"
    )


# 4. Scenario (FK đến Role)
class Scenario(BareBaseModel):
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
    )
    title: Mapped[Optional[str]] = mapped_column(String)
    img_url: Mapped[Optional[str]] = mapped_column(String)
    ai_role: Mapped[Optional[str]] = mapped_column(String)
    user_role: Mapped[Optional[str]] = mapped_column(String)
    extra_description: Mapped[Optional[str]] = mapped_column(String)
    expected_result: Mapped[Optional[list[str]]] = mapped_column(JSONB)
    sessions: Mapped[list["Session"]] = relationship(
        "Session", back_populates="scenario"
    )
    user: Mapped[Optional["User"]] = relationship("User", back_populates="scenario")

    type_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("scenariotypes.id", ondelete="SET NULL")
    )

    scenario_type: Mapped[Optional["ScenarioType"]] = relationship(
        "ScenarioType", back_populates="scenarios"
    )


# 5. Session (FK đến Scenario và User)
class Session(BareBaseModel):
    scenario_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("scenarios.id", ondelete="SET NULL")
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
    )
    start_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    end_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now, nullable=True
    )
    scenario: Mapped[Optional["Scenario"]] = relationship(
        "Scenario", back_populates="sessions"
    )
    user: Mapped[Optional["User"]] = relationship("User", back_populates="sessions")
    sentences: Mapped[list["Sentence"]] = relationship(
        "Sentence", back_populates="session"
    )
    completed_tasks: Mapped[Optional[list[str]]] = mapped_column(
        JSONB, default=[], server_default="[]"
    )


# 6. Sentence (FK đến Session và User)
class Sentence(BareBaseModel):
    session_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("sessions.id", ondelete="SET NULL")
    )
    ai_content: Mapped[Optional[List[Message]]] = mapped_column(JSONB)
    user_content: Mapped[Optional[Message]] = mapped_column(JSONB)
    session: Mapped[Optional["Session"]] = relationship(
        "Session", back_populates="sentences"
    )
    pronunciation_feedback: Mapped[Optional[PronunciationFeedback]] = mapped_column(
        JSONB
    )
    fluency_feedback: Mapped[Optional[FluencyFeedback]] = mapped_column(JSONB)
    accuracy_feedback: Mapped[Optional[AccuracyFeedback]] = mapped_column(JSONB)
    development_feedback: Mapped[Optional[DevelopmentFeedback]] = mapped_column(JSONB)
    vocabulary_feedback: Mapped[Optional[VocabularyFeedback]] = mapped_column(JSONB)


# 7. NotificationSubscription (FK đến User)
class NotificationSubscription(BareBaseModel):
    """Store Web Push subscriptions for users"""

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    endpoint: Mapped[str] = mapped_column(String, unique=True, index=True)
    p256dh_key: Mapped[str] = mapped_column(String)  # Encryption key
    auth_key: Mapped[str] = mapped_column(String)  # Auth secret
    user_agent: Mapped[Optional[str]] = mapped_column(String)  # Browser/device info
    is_active: Mapped[bool] = mapped_column(default=True)

    # Relationships
    user: Mapped["User"] = relationship(
        "User", back_populates="notification_subscriptions"
    )


# 8. Notification (FK đến User)
class Notification(BareBaseModel):
    """Store notification history"""

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(
        String, index=True
    )  # 'daily_reminder', 'streak', 'achievement', etc.
    title: Mapped[str] = mapped_column(String)
    body: Mapped[str] = mapped_column(String)
    data: Mapped[Optional[dict]] = mapped_column(JSONB)  # Extra payload

    is_read: Mapped[bool] = mapped_column(default=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notifications")
