"""SQLAlchemy models — users, products, price_history, alerts_sent."""
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

import config

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    telegram_id = Column(Integer, primary_key=True)
    username = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    products = relationship("Product", back_populates="user", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.telegram_id"), nullable=False, index=True)
    platform = Column(String(16), nullable=False)
    url = Column(Text, nullable=False)
    name = Column(Text, nullable=True)
    image_url = Column(Text, nullable=True)
    target_price = Column(Float, nullable=True)
    drop_percent = Column(Float, nullable=True)
    interval_min = Column(Integer, default=config.DEFAULT_INTERVAL_MIN)
    initial_price = Column(Float, nullable=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="products")
    history = relationship("PriceHistory", back_populates="product", cascade="all, delete-orphan")


class PriceHistory(Base):
    __tablename__ = "price_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    price = Column(Float, nullable=False)
    scraped_at = Column(DateTime, default=datetime.utcnow, index=True)

    product = relationship("Product", back_populates="history")


class AlertSent(Base):
    __tablename__ = "alerts_sent"
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    price = Column(Float, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow)


_engine = create_engine(f"sqlite:///{config.DB_PATH}", echo=False, future=True)
SessionLocal = sessionmaker(bind=_engine, autoflush=False, future=True)


def init_db() -> None:
    Base.metadata.create_all(_engine)
