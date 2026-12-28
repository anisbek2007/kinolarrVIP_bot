from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from database import register_user, fetchone
from keyboards import main_menu

router = Router()

@router.message(CommandStart())
async def start(message: Message):
    await register_user(message.from_user)
    await message.answer(
        f"🎬 <b>Kinolar VIP</b> ga xush kelibsiz, {message.from_user.first_name}!\n\n"
        "Kino nomi yoki kodini yuboring yoki menyudan tanlang.",
        reply_markup=main_menu()
    )

@router.message(F.text == "👤 Profil")
async def profile(message: Message):
    user = await fetchone("SELECT * FROM users WHERE user_id=?", (message.from_user.id,))
    premium = user.get("premium_until") if user else None
    await message.answer(
        f"👤 <b>Profil</b>\nID: <code>{message.from_user.id}</code>\n"
        f"Premium tugashi: {premium or 'Faol emas'}"
    )
