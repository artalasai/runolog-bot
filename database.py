"""
Database layer for runolog-bot.
"""

import os
import json
import logging
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from typing import Optional, AsyncIterator, List
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, func, update, delete, desc, and_
from models import Base, User, SpreadHistory, LessonProgress, StudiedRune, ConsultationBooking

logger = logging.getLogger(__name__)

_engine = None
_session_maker = None


def ensure_data_dir():
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    os.makedirs(d, exist_ok=True)


async def init_db():
    global _engine, _session_maker
    ensure_data_dir()
    from config import config
    _engine = create_async_engine(config.database_url, echo=False)
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    _session_maker = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    logger.info(f"DB initialized: {config.database_url}")


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    if _session_maker is None:
        raise RuntimeError("DB not initialized")
    async with _session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ===================== USERS =====================

async def get_user(telegram_id: int) -> User:
    async with get_session() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            user = User(telegram_id=telegram_id)
            session.add(user)
            await session.flush()
            await session.refresh(user)
        return user


async def update_user(user_id: int, **kwargs) -> None:
    async with get_session() as session:
        await session.execute(
            update(User).where(User.id == user_id).values(**kwargs)
        )


# ===================== SPREADS =====================

async def save_spread(
    user_id: int,
    spread_key: str = "",
    spread_name: str = "",
    cards_json: str = "[]",
    question: Optional[str] = None,
) -> SpreadHistory:
    async with get_session() as session:
        record = SpreadHistory(
            user_id=user_id,
            spread_key=spread_key,
            spread_name=spread_name,
            cards_json=cards_json,
            question=question,
        )
        session.add(record)
        await session.flush()
        await session.refresh(record)
        return record


async def get_spread_history(user_id: int, limit: int = 20) -> List[SpreadHistory]:
    async with get_session() as session:
        result = await session.execute(
            select(SpreadHistory)
            .where(SpreadHistory.user_id == user_id)
            .order_by(desc(SpreadHistory.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())


async def get_spread_by_id(spread_id: int) -> Optional[SpreadHistory]:
    async with get_session() as session:
        result = await session.execute(
            select(SpreadHistory).where(SpreadHistory.id == spread_id)
        )
        return result.scalar_one_or_none()


async def check_daily_spread_limit(user_id: int) -> bool:
    """Проверяет дневной лимит раскладов. Премиум — без лимита."""
    user = await get_user_by_id(user_id)
    if user and user.subscription_status == "premium":
        return True
    async with get_session() as session:
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        result = await session.execute(
            select(func.count(SpreadHistory.id))
            .where(
                SpreadHistory.user_id == user_id,
                SpreadHistory.created_at >= today,
            )
        )
        count = result.scalar() or 0
        return count < 5


async def get_user_stats(user_id: int) -> dict:
    """Получить статистику пользователя."""
    async with get_session() as session:
        spreads = await session.execute(
            select(func.count(SpreadHistory.id))
            .where(SpreadHistory.user_id == user_id)
        )
        total_spreads = spreads.scalar() or 0

        lessons = await session.execute(
            select(func.count(LessonProgress.id))
            .where(LessonProgress.user_id == user_id, LessonProgress.completed == True)
        )
        total_quizzes = lessons.scalar() or 0

        correct = await session.execute(
            select(func.sum(LessonProgress.score))
            .where(LessonProgress.user_id == user_id)
        )
        total_correct = correct.scalar() or 0

        user = await get_user_by_id(user_id)
        streak = user.streak_days if user else 0

        # Уровень (простой расчёт: level = кол-во пройденных уроков // 6 + 1)
        level = min(total_quizzes // 6 + 1, 5) if total_quizzes else 1

    return {
        "total_spreads": total_spreads,
        "total_quizzes": total_quizzes,
        "total_correct": total_correct,
        "streak_days": streak,
        "level": level,
    }


async def get_user_by_id(user_id: int) -> Optional[User]:
    async with get_session() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()


# ===================== LESSONS =====================

async def get_lesson_progress(user_id: int, lesson_id: str) -> Optional[LessonProgress]:
    async with get_session() as session:
        result = await session.execute(
            select(LessonProgress).where(
                LessonProgress.user_id == user_id,
                LessonProgress.lesson_id == lesson_id,
            )
        )
        return result.scalar_one_or_none()


async def save_lesson_progress(
    user_id: int,
    lesson_id: str,
    completed: bool = True,
    score: int = 0,
    max_score: Optional[int] = None,
) -> LessonProgress:
    """Сохранить или обновить прогресс урока."""
    async with get_session() as session:
        existing = await session.execute(
            select(LessonProgress).where(
                LessonProgress.user_id == user_id,
                LessonProgress.lesson_id == lesson_id,
            )
        )
        record = existing.scalar_one_or_none()

        if record:
            record.completed = completed
            record.score = score
            if max_score is not None:
                record.max_score = max_score
            if completed:
                record.completed_at = datetime.utcnow()
        else:
            record = LessonProgress(
                user_id=user_id,
                lesson_id=lesson_id,
                completed=completed,
                score=score,
                max_score=max_score or 0,
                completed_at=datetime.utcnow() if completed else None,
            )
            session.add(record)

        await session.flush()
        await session.refresh(record)
        return record


# ===================== STUDIED RUNES =====================

async def get_studied_count(user_id: int) -> int:
    async with get_session() as session:
        result = await session.execute(
            select(func.count(StudiedRune.id)).where(
                StudiedRune.user_id == user_id,
                StudiedRune.studied == True,
            )
        )
        return result.scalar() or 0


async def toggle_studied_card(user_id: int, rune_id: str) -> bool:
    """Переключить статус изучения руны. Возвращает новый статус (True = studied)."""
    async with get_session() as session:
        existing = await session.execute(
            select(StudiedRune).where(
                StudiedRune.user_id == user_id,
                StudiedRune.rune_id == rune_id,
            )
        )
        record = existing.scalar_one_or_none()

        if record:
            record.studied = not record.studied
            new_status = record.studied
        else:
            record = StudiedRune(user_id=user_id, rune_id=rune_id, studied=True)
            session.add(record)
            new_status = True

        await session.flush()
        return new_status


# ===================== CONSULTATIONS =====================

async def create_consultation_booking(
    user_id: int,
    master_id: str,
    service_name: str,
    price_stars: int,
    master_contact: str,
) -> ConsultationBooking:
    async with get_session() as session:
        booking = ConsultationBooking(
            user_id=user_id,
            master_id=master_id,
            service_name=service_name,
            price_stars=price_stars,
            master_contact=master_contact,
            status="pending",
        )
        session.add(booking)
        await session.flush()
        await session.refresh(booking)
        return booking


async def get_consultation_by_id(booking_id: int) -> Optional[ConsultationBooking]:
    async with get_session() as session:
        result = await session.execute(
            select(ConsultationBooking).where(ConsultationBooking.id == booking_id)
        )
        return result.scalar_one_or_none()


async def get_user_consultations(user_id: int) -> List[ConsultationBooking]:
    async with get_session() as session:
        result = await session.execute(
            select(ConsultationBooking)
            .where(ConsultationBooking.user_id == user_id)
            .order_by(desc(ConsultationBooking.created_at))
            .limit(20)
        )
        return list(result.scalars().all())


async def pay_consultation_booking(booking_id: int, payload_id: str) -> None:
    async with get_session() as session:
        await session.execute(
            update(ConsultationBooking)
            .where(ConsultationBooking.id == booking_id)
            .values(status="paid", payload_id=payload_id, paid_at=datetime.utcnow())
        )


async def complete_consultation(booking_id: int) -> None:
    async with get_session() as session:
        await session.execute(
            update(ConsultationBooking)
            .where(ConsultationBooking.id == booking_id)
            .values(status="completed")
        )
