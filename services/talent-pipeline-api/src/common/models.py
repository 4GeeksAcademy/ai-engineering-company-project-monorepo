"""
SQLAlchemy ORM models for the Talent Pipeline API.

These models mirror the tables defined in ``migrations/init.sql`` and are
used by the SQLAlchemy-backed repositories when ``DATABASE_URL`` is set.
"""

import time

from sqlalchemy import Boolean, Column, Double, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False)
    display_name = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="recruiter")
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(Double, nullable=False, default=time.time)
    updated_at = Column(Double, nullable=True)


class PositionModel(Base):
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), unique=True, nullable=False)
    department = Column(String(255), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(Double, nullable=False, default=time.time)
    updated_at = Column(Double, nullable=True)

    candidates = relationship("CandidateModel", back_populates="position")


class CandidateModel(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    position_id = Column(Integer, ForeignKey(
        "positions.id", ondelete="SET NULL"), nullable=True)
    phone = Column(String(50), nullable=False, default="")
    referral_source = Column(String(255), nullable=False, default="")
    status = Column(String(50), nullable=False, default="received")
    stage = Column(String(50), nullable=False, default="pending")
    created_at = Column(Double, nullable=False, default=time.time)
    updated_at = Column(Double, nullable=True)

    position = relationship("PositionModel", back_populates="candidates")
    notes = relationship(
        "NoteModel", back_populates="candidate", cascade="all, delete-orphan")


class NoteModel(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(Integer, ForeignKey(
        "candidates.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    author = Column(String(255), nullable=False, default="")
    created_at = Column(Double, nullable=False, default=time.time)

    candidate = relationship("CandidateModel", back_populates="notes")
