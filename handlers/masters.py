"""
Мастера-рунологи — консультации с оплатой через Stars.
"""

import logging
from aiogram import Router, F
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    FSInputFile, LabeledPrice, PreCheckoutQuery,
)
from aiogram.filters import Command

from database import (
    get_user, get_consultation_by_id, create_consultation_booking,
    pay_consultation_booking, get_user_consultations,
)
from knowledge.masters import get_all_masters, get_master_by_id
from utils.keyboards import back_kb
from utils.md_sanitize import sanitize_md
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
masters_router = Router()


async def show_masters_list(event):
    """Показать список мастеров."""
    masters = get_all_masters()
    if not masters:
        await event.answer(
            "👨‍🏫 *Консультации*\n\nПока нет активных мастеров. Загляни позже!",
            reply_markup=back_kb("menu_main"),
        )
        return

    buttons = []
    for m in masters:
        star_count = int(round(m["rating"]))
        stars = "⭐" * star_count
        min_price = min(s["price_stars"] for s in m["services"])
        buttons.append([
            InlineKeyboardButton(
                text=f"{m['name']} {stars} — от {min_price} ⭐",
                callback_data=f"master_view:{m['id']}",
            )
        ])
    buttons.append([InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")])

    msg = event if not hasattr(event, "message") else event.message
    if hasattr(event, "answer"):
        await event.answer()

    await _safe_edit(
        msg,
        "👨‍🏫 *Консультации рунологов*\n\n"
        "Выбери мастера для консультации:\n"
        "После оплаты получишь прямую ссылку на специалиста.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@masters_router.callback_query(F.data == "masters_menu")
async def callback_masters_menu(callback: CallbackQuery):
    await show_masters_list(callback)


@masters_router.message(Command("masters"))
async def cmd_masters(message: Message):
    await show_masters_list(message)


@masters_router.callback_query(F.data.startswith("master_view:"))
async def callback_master_view(callback: CallbackQuery):
    """Профиль мастера."""
    master_id = callback.data.split(":", 1)[1]
    master = get_master_by_id(master_id)
    if not master:
        await callback.answer("Мастер не найден")
        return

    star_count = int(round(master["rating"]))
    stars = "⭐" * star_count

    text = f"👨‍🏫 *{master['name']}* {stars}\n\n{master['bio']}\n\n📋 *Услуги:*\n"
    buttons = []
    for i, s in enumerate(master["services"]):
        text += f"\n• {s['name']} — *{s['price_stars']} ⭐* ({s['duration']})"
        buttons.append([InlineKeyboardButton(text=f"{s['name']} — {s['price_stars']} ⭐",
                        callback_data=f"master_booking:{master_id}:{i}")])

    text += f"\n\n💬 Связь: @{master['contact']}"
    buttons.append([InlineKeyboardButton(text="◀️ К мастерам", callback_data="masters_menu")])

    msg = callback.message
    if master.get("photo"):
        try:
            await msg.answer_photo(FSInputFile(master["photo"]), caption=text,
                                   reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
            await callback.answer(); return
        except Exception: pass

    await _safe_edit(msg, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()


@masters_router.callback_query(F.data.startswith("master_booking:"))
async def callback_master_booking(callback: CallbackQuery):
    """Выбор услуги."""
    parts = callback.data.split(":")
    master_id, service_idx = parts[1], int(parts[2])
    master = get_master_by_id(master_id)
    if not master or service_idx >= len(master["services"]):
        await callback.answer("Услуга не найдена"); return

    service = master["services"][service_idx]
    text = f"👨‍🏫 *{master['name']}*\n📋 *{service['name']}*\n💰 *{service['price_stars']} ⭐*\n⏱ {service['duration']}\n\nПосле оплаты получишь ссылку на мастера."

    await _safe_edit(callback.message, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💳 Оплатить {service['price_stars']} ⭐",
                              callback_data=f"master_pay:{master_id}:{service_idx}")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"master_view:{master_id}")],
    ]))
    await callback.answer()


@masters_router.callback_query(F.data.startswith("master_pay:"))
async def callback_master_pay(callback: CallbackQuery):
    """Оплата."""
    parts = callback.data.split(":")
    master_id, service_idx = parts[1], int(parts[2])
    master = get_master_by_id(master_id)
    if not master or service_idx >= len(master["services"]):
        await callback.answer("Услуга не найдена"); return

    service = master["services"][service_idx]
    user = await get_user(telegram_id=callback.from_user.id)

    booking = await create_consultation_booking(
        user_id=user.id, master_id=master_id,
        service_name=service["name"], price_stars=service["price_stars"],
        master_contact=master["contact"],
    )

    await callback.message.answer_invoice(
        title=f"Консультация: {master['name']}",
        description=service["name"],
        provider_token="", currency="XTR",
        prices=[LabeledPrice(label=service["name"], amount=service["price_stars"])],
        payload=f"consultation:{booking.id}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"Оплатить {service['price_stars']} ⭐", pay=True)],
        ]),
    )
    await callback.answer()


@masters_router.pre_checkout_query(lambda q: q.invoice_payload.startswith("consultation:"))
async def master_pre_checkout(q: PreCheckoutQuery):
    await q.answer(ok=True)


@masters_router.message(F.successful_payment, F.successful_payment.invoice_payload.startswith("consultation:"))
async def master_payment_success(message: Message):
    """Успех оплаты."""
    payload = message.successful_payment.invoice_payload
    booking_id = int(payload.split(":")[1])
    charge_id = message.successful_payment.telegram_payment_charge_id

    await pay_consultation_booking(booking_id, charge_id)
    booking = await get_consultation_by_id(booking_id)
    if not booking:
        await message.answer("❌ Ошибка. Напиши @Artaltech"); return

    await message.answer(
        sanitize_md(
            f"✅ *Оплата прошла успешно!*\n\n"
            f"👨‍🏫 *Мастер:* {booking.master_id}\n"
            f"📋 *Услуга:* {booking.service_name}\n"
            f"💰 *Оплачено:* {booking.price_stars} ⭐\n\n"
            f"💬 *Свяжись с мастером:* @{booking.master_contact}\n\n"
            f"Напиши ему в Telegram, чтобы договориться о времени. 🙌"
        ),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"💬 Написать @{booking.master_contact}",
                                  url=f"https://t.me/{booking.master_contact}")],
            [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
        ]),
    )
