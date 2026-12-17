from sqlalchemy import String, Integer, Boolean, Text, DateTime, ForeignKey, JSON, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default='citizen')
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

class Scheme(Base):
    __tablename__ = 'schemes'
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(300), index=True)
    ministry: Mapped[str] = mapped_column(String(300), default='Government of India')
    category: Mapped[str] = mapped_column(String(100), index=True)
    jurisdiction: Mapped[str] = mapped_column(String(100), default='Central')
    states: Mapped[list] = mapped_column(JSON, default=list)
    summary: Mapped[str] = mapped_column(Text)
    benefits: Mapped[str] = mapped_column(Text, default='Refer to the official scheme page for current benefits.')
    eligibility: Mapped[list] = mapped_column(JSON, default=list)
    documents: Mapped[list] = mapped_column(JSON, default=list)
    application_steps: Mapped[list] = mapped_column(JSON, default=list)
    official_url: Mapped[str] = mapped_column(String(1000))
    source_name: Mapped[str] = mapped_column(String(300), default='Official government source')
    source_checked: Mapped[str] = mapped_column(String(30), default='2026-11-13')
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    provenance: Mapped[str] = mapped_column(String(100), default='curated_official_link')

class SavedScheme(Base):
    __tablename__ = 'saved_schemes'
    __table_args__ = (UniqueConstraint('user_id', 'scheme_id', name='uq_saved_user_scheme'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    scheme_id: Mapped[int] = mapped_column(ForeignKey('schemes.id'))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
