"""
Премиум подписка через Telegram Stars.
"""

import logging
from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, LabeledPrice, InlineKeyboardMarkup, InlineKeyboardButton, PreCheckoutQuery
from aiogram.filters import Command

from database import get_user, update_user
from utils.keyboards import back_kb
from utils.md_sanitize import sanitize_md
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
premium_router = Router()

SUBSCRIPTION_PRICES = {
    "monthly": 50,
    "yearly": 500,
}


async def callback_subscribe_menu(callback: CallbackQuery):
    """Показать меню подписки."""
    user = await get_user(telegram_id=callback.from_user.id)

    text = (
        "⭐ *Премиум подписка*\n\n"
        "Премиум открывает:\n"
        "• Все расклады (включая Иггдрасиль, Норны, Крест)\n"
        "• Все игры (Спринт, Мастер эттиров)\n"
        "• Без лимитов на расклады и игры\n"
        "• Глубокий AI-анализ раскладов (скоро)\n\n"
    )

    if user.subscription_status == "premium":
        until = user.subscription_until.strftime("%d.%m.%Y") if user.subscription_until else "?"
        text += f"✅ *Премиум активен* до {until}"
        await callback.answer()
        await _safe_edit(callback.message, text, reply_markup=back_kb("menu:profile"))
    else:
        text += (
            f"💰 *Цены:*\n"
            f"• Месяц — {SUBSCRIPTION_PRICES['monthly']} ⭐\n"
            f"• Год — {SUBSCRIPTION_PRICES['yearly']} ⭐ (скидка!)\n\n"
            f"Telegram Stars — внутренняя валюта Telegram. Купи их в настройках!"
        )

        await callback.answer()
        await _safe_edit(callback.message, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"Месяц — {SUBSCRIPTION_PRICES['monthly']} ⭐", callback_data="premium:buy:monthly")],
            [InlineKeyboardButton(text=f"Год — {SUBSCRIPTION_PRICES['yearly']} ⭐", callback_data="premium:buy:yearly")],
            [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
        ]))


@premium_router.callback_query(F.data.startswith("premium:buy:"))
async def callback_premium_buy(callback: CallbackQuery):
    """Оплатить подписку."""
    period = callback.data.split(":", 2)[2]
    price = SUBSCRIPTION_PRICES.get(period)

    if not price:
        await callback.answer("Неверный период")
        return

    user = await get_user(telegram_id=callback.from_user.id)

    period_label = "На месяц" if period == "monthly" else "На год"
    days = 30 if period == "monthly" else 365

    await callback.message.answer_invoice(
        title=f"Премиум в Рунологе — {period_label}",
        description=f"Доступ ко всем функциям на {days} дней",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=period_label, amount=price)],
        payload=f"runolog_premium:{user.id}:{period}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"Оплатить {price} ⭐", pay=True)],
        ]),
    )
    await callback.answer()


@premium_router.pre_checkout_query(lambda q: q.invoice_payload.startswith("runolog_premium:"))
async def premium_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    """Проверка перед оплатой."""
    await pre_checkout_query.answer(ok=True)


@premium_router.message(F.successful_payment, F.successful_payment.invoice_payload.startswith("runolog_premium:"))
async def premium_payment_success(message: Message):
    """Успешная оплата."""
    payload = message.successful_payment.invoice_payload
    parts = payload.split(":")
    user_id = int(parts[1])
    period = parts[2]

    days = 30 if period == "monthly" else 365
    until = datetime.utcnow() + timedelta(days=days)

    user = await get_user(telegram_id=message.from_user.id)
    await update_user(user.id, subscription_status="premium", subscription_until=until)

    await message.answer(
        sanitize_md(
            f"✅ *Премиум активирован!*\n\n"
            f"Спасибо за поддержку! 🙌\n"
            f"Доступ открыт до {until.strftime('%d.%m.%Y')}\n\n"
            f"Наслаждайся всеми возможностями Рунолога!"
        ),
        reply_markup=back_kb("menu_main"),
    )


@premium_router.message(Command("subscribe"))
async def cmd_premium(message: Message):
    """Команда /subscribe."""
    # Показываем меню подписки
    # Создаём фиктивный callback
    class FakeCallback:
        class FakeMessage:
            def __init__(self, msg):
                self.message_id = msg.message_id
                self.chat = msg.chat
                self.from_user = msg.from_user
            async def edit_text(self, *a, **kw): pass
            async def answer(self, *a, **kw): pass
        def __init__(self, msg):
            self.message = self.FakeMessage(msg)
            self.from_user = msg.from_user
        async def answer(self, *a, **kw): pass

    await callback_subscribe_menu(FakeCallback(message))
