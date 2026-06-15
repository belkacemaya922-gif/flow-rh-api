from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database.database import Base


class User(Base):
    __tablename__ = "users"

    id              = Column(Integer, primary_key=True, index=True)
    username        = Column(String, unique=True, index=True, nullable=False)
    email           = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active       = Column(Boolean, default=True)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())


class Prediction(Base):
    __tablename__ = "predictions"

    id                    = Column(Integer, primary_key=True, index=True)
    username              = Column(String, index=True)
    age                   = Column(Integer)
    department            = Column(String)
    job_role              = Column(String)
    monthly_income        = Column(Float)
    overtime              = Column(Boolean)
    job_satisfaction      = Column(Integer)
    work_life_balance     = Column(Integer)
    attrition_probability = Column(Float)
    attrition_risk        = Column(String)
    prediction            = Column(Boolean)
    created_at            = Column(DateTime(timezone=True), server_default=func.now())


class WellbeingPrediction(Base):
    __tablename__ = "wellbeing_predictions"

    id              = Column(Integer, primary_key=True, index=True)
    username        = Column(String, index=True)
    age             = Column(Integer)
    department      = Column(String)
    job_role        = Column(String)
    wellbeing_score = Column(Float)
    wellbeing_level = Column(String)
    alert           = Column(Boolean)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())
