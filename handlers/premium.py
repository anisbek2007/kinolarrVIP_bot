from aiogram import Router, F
from aiogram.types import Message
from database import fetchone, execute

router = Router()

@router.message(F.text == "👑 Premium")
async def premium(message: Message):
    row = await fetchone("SELECT premium_until FROM users WHERE user_id=?", (message.from_user.id,))
    expiry = (row or {}).get("premium_until") or "Faol emas"
    await message.answer(
        "👑 <b>Premium obuna</b>\nTarif va to‘lov bo‘yicha administratorga murojaat qiling.\n"
        f"Amaldagi muddat: {expiry}"
    )

@router.message(F.text.startswith("/request"))
async def request_movie(message: Message):
    request_text = message.text.partition(" ")[2].strip()
    if not request_text:
        return await message.answer("Foydalanish: /request Kino nomi")
    await execute("INSERT INTO requests(user_id,request) VALUES(?,?)",
                  (message.from_user.id, request_text))
    await message.answer("✅ Kino so‘rovingiz saqlandi. Admin ko‘rib chiqadi.")
