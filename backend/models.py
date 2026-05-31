from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Time, Numeric, ForeignKey, JSON
)
from sqlalchemy.dialects.postgresql import INET, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(Integer, unique=True)
    name = Column(String(255), nullable=False)
    house_classification = Column(String(100))
    google_stars = Column(Numeric(2, 1))
    baseline_price_jpy = Column(Integer)
    address = Column(Text)
    telephone = Column(String(50))
    has_direct_booking = Column(Boolean, default=False)
    primary_website = Column(String(255))
    primary_ota = Column(String(100))
    other_channels = Column(ARRAY(Text))
    amenities = Column(Text)
    details = Column(Text)
    parking = Column(String(200))
    check_in_time = Column(Time)
    check_out_time = Column(Time)
    sleep_capacity = Column(Integer)
    bedrooms = Column(Integer)
    beds = Column(Integer)
    bathrooms = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

    shadowbans = relationship("Shadowban", back_populates="competitor")


class Shadowban(Base):
    __tablename__ = "shadowban_list"

    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id", ondelete="CASCADE"))
    ip_address = Column(INET)
    browser_fingerprint = Column(String(255))
    email = Column(String(255))
    reason = Column(Text)
    ban_tier = Column(String(20), default="AMBER")
    banned_at = Column(DateTime, server_default=func.now())
    last_attempt = Column(DateTime)
    attempt_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

    competitor = relationship("Competitor", back_populates="shadowbans")
    events = relationship("BanEvent", back_populates="shadowban", cascade="all, delete-orphan")


class BanEvent(Base):
    __tablename__ = "ban_events"

    id = Column(Integer, primary_key=True, index=True)
    shadowban_id = Column(Integer, ForeignKey("shadowban_list.id", ondelete="CASCADE"))
    event_type = Column(String(50), nullable=False)
    ip_used = Column(INET)
    details = Column(JSON, default={})
    created_at = Column(DateTime, server_default=func.now())

    shadowban = relationship("Shadowban", back_populates="events")
    notifications = relationship("NotificationLog", back_populates="event", cascade="all, delete-orphan")


class NotificationLog(Base):
    __tablename__ = "notification_log"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("ban_events.id", ondelete="SET NULL"))
    email_sent_to = Column(String(255))
    subject = Column(Text)
    sent_at = Column(DateTime, server_default=func.now())
    status = Column(String(20), default="SENT")

    event = relationship("BanEvent", back_populates="notifications")
