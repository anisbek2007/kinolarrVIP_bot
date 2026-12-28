from aiogram import Router, F
from aiogram.types import Message
from database import fetchall
from handlers.movies import movie_caption

router = Router()

@router.message(F.text == "❤️ Sevimlilar")
async def favorites(message: Message):
    rows = await fetchall(
        "SELECT m.* FROM movies m JOIN favorites f ON f.movie_id=m.id "
        "WHERE f.user_id=? ORDER BY f.created_at DESC",
        (message.from_user.id,)
    )
    if not rows:
        return await message.answer("Sevimlilar ro‘yxati bo‘sh.")
    for movie in rows:
        await message.answer(movie_caption(movie))
