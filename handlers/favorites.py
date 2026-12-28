
from aiogram import Router, F
from aiogram.types import Message

from database import fetchall
from handlers.movies import movie_caption, can_watch

router = Router()


@router.message(F.text == "❤️ Sevimlilar")
async def favorites(message: Message):
    rows = await fetchall(
        "SELECT m.* FROM movies m "
        "JOIN favorites f ON f.movie_id=m.id "
        "WHERE f.user_id=? ORDER BY f.created_at DESC",
        (message.from_user.id,)
    )

    if not rows:
        return await message.answer("Sevimlilar ro‘yxati bo‘sh.")

    sent = 0

    for movie in rows:
        if not await can_watch(message.from_user.id, movie):
            continue

        await message.answer(movie_caption(movie))
        sent += 1

    if sent == 0:
        await message.answer(
            "👑 Sevimlilaringizdagi kinolar Premium uchun."
        )
