"""CRUD helpers — thin wrapper around SQLAlchemy session."""
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import func, select

import config
from db.models import AlertSent, PriceHistory, Product, SessionLocal, User


def get_or_create_user(telegram_id: int, username: Optional[str]) -> User:
    with SessionLocal() as s:
        user = s.get(User, telegram_id)
        if user is None:
            user = User(telegram_id=telegram_id, username=username)
            s.add(user)
            s.commit()
            s.refresh(user)
        elif username and user.username != username:
            user.username = username
            s.commit()
        s.expunge(user)
        return user


def count_user_products(user_id: int) -> int:
    with SessionLocal() as s:
        return s.scalar(
            select(func.count(Product.id)).where(Product.user_id == user_id, Product.active == True)
        ) or 0


def add_product(
    user_id: int,
    platform: str,
    url: str,
    name: str,
    image_url: Optional[str],
    initial_price: float,
    target_price: Optional[float],
    drop_percent: Optional[float],
) -> Product:
    with SessionLocal() as s:
        p = Product(
            user_id=user_id,
            platform=platform,
            url=url,
            name=name,
            image_url=image_url,
            initial_price=initial_price,
            target_price=target_price,
            drop_percent=drop_percent or config.DEFAULT_DROP_PERCENT,
        )
        s.add(p)
        s.flush()
        s.add(PriceHistory(product_id=p.id, price=initial_price))
        s.commit()
        s.refresh(p)
        s.expunge(p)
        return p


def list_user_products(user_id: int, active_only: bool = True) -> List[Product]:
    with SessionLocal() as s:
        q = select(Product).where(Product.user_id == user_id)
        if active_only:
            q = q.where(Product.active == True)
        rows = s.scalars(q.order_by(Product.id)).all()
        for r in rows:
            s.expunge(r)
        return rows


def get_product(product_id: int) -> Optional[Product]:
    with SessionLocal() as s:
        p = s.get(Product, product_id)
        if p:
            s.expunge(p)
        return p


def remove_product(product_id: int, user_id: int) -> bool:
    with SessionLocal() as s:
        p = s.get(Product, product_id)
        if not p or p.user_id != user_id:
            return False
        s.delete(p)
        s.commit()
        return True


def set_product_active(product_id: int, active: bool) -> None:
    with SessionLocal() as s:
        p = s.get(Product, product_id)
        if p:
            p.active = active
            s.commit()


def update_product_target(product_id: int, user_id: int, target_price: Optional[float] = None,
                          drop_percent: Optional[float] = None, interval_min: Optional[int] = None) -> bool:
    with SessionLocal() as s:
        p = s.get(Product, product_id)
        if not p or p.user_id != user_id:
            return False
        if target_price is not None:
            p.target_price = target_price
        if drop_percent is not None:
            p.drop_percent = drop_percent
        if interval_min is not None:
            p.interval_min = interval_min
        s.commit()
        return True


def record_price(product_id: int, price: float) -> None:
    with SessionLocal() as s:
        s.add(PriceHistory(product_id=product_id, price=price))
        s.commit()


def get_price_history(product_id: int, days: int = 30) -> List[PriceHistory]:
    since = datetime.utcnow() - timedelta(days=days)
    with SessionLocal() as s:
        rows = s.scalars(
            select(PriceHistory)
            .where(PriceHistory.product_id == product_id, PriceHistory.scraped_at >= since)
            .order_by(PriceHistory.scraped_at)
        ).all()
        for r in rows:
            s.expunge(r)
        return rows


def reference_price(product_id: int, window_days: int = config.REFERENCE_WINDOW_DAYS) -> Optional[float]:
    """Reference = max(initial_price, avg over window)."""
    since = datetime.utcnow() - timedelta(days=window_days)
    with SessionLocal() as s:
        rows = s.scalars(
            select(PriceHistory).where(
                PriceHistory.product_id == product_id,
                PriceHistory.scraped_at >= since,
            )
        ).all()
        if not rows:
            return None
        avg = sum(r.price for r in rows) / len(rows)
        p = s.get(Product, product_id)
        initial = p.initial_price if p and p.initial_price else avg
        return max(initial, avg)


def lowest_in_window(product_id: int, days: int = 30) -> Optional[float]:
    history = get_price_history(product_id, days)
    if not history:
        return None
    return min(h.price for h in history)


def recent_alert(product_id: int, hours: int = config.ALERT_COOLDOWN_HOURS) -> Optional[AlertSent]:
    since = datetime.utcnow() - timedelta(hours=hours)
    with SessionLocal() as s:
        row = s.scalars(
            select(AlertSent)
            .where(AlertSent.product_id == product_id, AlertSent.sent_at >= since)
            .order_by(AlertSent.sent_at.desc())
        ).first()
        if row:
            s.expunge(row)
        return row


def record_alert(product_id: int, price: float) -> None:
    with SessionLocal() as s:
        s.add(AlertSent(product_id=product_id, price=price))
        s.commit()


def all_active_products() -> List[Product]:
    with SessionLocal() as s:
        rows = s.scalars(select(Product).where(Product.active == True)).all()
        for r in rows:
            s.expunge(r)
        return rows
