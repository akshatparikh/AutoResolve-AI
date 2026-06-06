# pyrefly: ignore [missing-import]
from sqlalchemy import Column, Integer, String, Text, DateTime
from app.database import Base
from datetime import datetime

class DBLogEntry(Base):
    __tablename__ = "log_entries"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(String, index=True)
    message = Column(Text)
    service = Column(String, index=True)
    level = Column(String, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class DBIncident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    overall_severity = Column(String, index=True)
    total_incidents = Column(Integer)
    affected_services = Column(String)  # JSON string
    severity_breakdown = Column(String) # JSON string
    ai_analysis = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
