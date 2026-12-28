
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from database import fetchall, fetchone, execute
from keyboards import movie_actions

router = Router()


MENU_BUTTONS = {
    "🔎 Kino qidirish",
    "📂 Kategoriyalar",
    "🆕 Yangi kinolar",
    "🔥 Mashhur kinolar",
    "❤️ Sevimlilar",
    "👑 Premium",
    "📩 Kino so‘rash",
    "👤 Profil",
    "🎬 Kinolar",
    "📊 Statistika",
    "🔐 Kanallar",
    "📨 Xabar yuborish",
    "👥 Foydalanuvchilar",
    "📥 Zayavkalar",
    "🎨 Dizayn",
    "⚙️ Sozlamalar",
    "✉️ Kino so‘rovlari",
    "⏪ Orqaga",
    "⬅️ Orqaga",
    "📥 Kino yuklash",
    "📦 Ko‘p kino yuklash",
    "📝 Kino tahrirlash",
    "🗑 Kino o‘chirish",
    "📋 Kinolar ro‘yxati",
    "👑 Premium kinolar",
    "🌍 Ommaviy kinolar",
    "🎨 Kino uslubi",
    "❌ Bekor qilish",
}


def has_active_premium(user):
    if not user or not user.get("premium_until"):
        return False

    try:
        expiry = datetime.fromisoformat(user["premium_until"])
        return expiry > datetime.now()
    except (ValueError, TypeError):
        return False


async def get_movie_style():
    setting = await fetchone(
        "SELECT value FROM settings WHERE key=?",
        ("movie_style",)
    )

    if setting and setting.get("value") in ("detailed", "compact"):
        return setting["value"]

    return "detailed"


def movie_caption(movie, style="detailed"):
    title = movie.get("title") or "Noma’lum"
    code = movie.get("code") or "—"
    description = movie.get("description") or ""

    if style == "compact":
        return (
            f"🎬 <b>{title}</b>\n"
            f"🔢 Kod: <code>{code}</code>\n\n"
            f"{description}"
        )

    return (
        f"🎬 <b>{title}</b>\n"
        f"📅 Yil: {movie.get('year') or 'Noma’lum'}\n"
        f"🎭 Janr: {movie.get('genre') or 'Noma’lum'}\n"
        f"🌐 Til: {movie.get('language') or 'Noma’lum'}\n"
        f"🎞 Sifat: {movie.get('quality') or 'Noma’lum'}\n"
        f"🔢 Kod: <code>{code}</code>\n\n"
        f"{description}"
    )


async def can_watch(user_id, movie):
    if not movie.get("is_premium"):
        return True

    user = await fetchone(
        "SELECT premium_until FROM users WHERE user_id=?",
        (user_id,)
    )

    return has_active_premium(user)


async def send_movie(message, movie):
    if not await can_watch(message.from_user.id, movie):
        return await message.answer(
            "👑 <b>Bu kino faqat Premium foydalanuvchilar uchun!</b>\n\n"
            "Kinoni ko‘rish uchun Premium obuna kerak."
        )

    await execute(
        "UPDATE movies SET views=views+1 WHERE id=?",
        (movie["id"],)
    )

    style = await get_movie_style()
    caption = movie_caption(movie, style)
    markup = movie_actions(movie["code"])

    if movie.get("poster"):
        await message.answer_photo(
            movie["poster"],
            caption=caption,
            reply_markup=markup
        )
    elif movie.get("file_id"):
        await message.answer_video(
            movie["file_id"],
            caption=caption,
            reply_markup=markup
        )
    else:
        await message.answer(
            caption,
            reply_markup=markup
        )


@router.message(F.text == "🔎 Kino qidirish")
async def ask_search(message: Message):
    await message.answer("🔎 Kino nomini yoki kodini yuboring.")


@router.message(F.text == "📂 Kategoriyalar")
async def categories(message: Message):
    rows = await fetchall(
        """
        SELECT DISTINCT category
        FROM movies
        WHERE category IS NOT NULL
        AND category!=''
        AND is_premium=0
        ORDER BY category
        """
    )

    if not rows:
        return await message.answer("Hozircha kategoriyalar mavjud emas.")

    await message.answer(
        "📂 <b>Kategoriyalar:</b>\n\n"
        + "\n".join("• " + row["category"] for row in rows)
        + "\n\nKino topish uchun kategoriya nomini yuboring."
    )


@router.message(F.text == "🆕 Yangi kinolar")
async def newest(message: Message):
    rows = await fetchall(
        """
        SELECT * FROM movies
        WHERE is_premium=0
        ORDER BY id DESC
        LIMIT 10
        """
    )

    if not rows:
        return await message.answer("Hozircha kino yo‘q.")

    for movie in rows:
        await send_movie(message, movie)


@router.message(F.text == "🔥 Mashhur kinolar")
async def popular(message: Message):
    rows = await fetchall(
        """
        SELECT * FROM movies
        WHERE is_premium=0
        ORDER BY views DESC
        LIMIT 10
        """
    )

    if not rows:
        return await message.answer("Hozircha kino yo‘q.")

    for movie in rows:
        await send_movie(message, movie)


@router.callback_query(F.data.startswith("fav:"))
async def favorite_toggle(call: CallbackQuery):
    code = call.data.split(":", 1)[1]

    movie = await fetchone(
        "SELECT id FROM movies WHERE code=?",
        (code,)
    )

    if not movie:
        return await call.answer("Kino topilmadi.", show_alert=True)

    exists = await fetchone(
        """
        SELECT 1 AS ok
        FROM favorites
        WHERE user_id=? AND movie_id=?
        """,
        (call.from_user.id, movie["id"])
    )

    if exists:
        await execute(
            """
            DELETE FROM favorites
            WHERE user_id=? AND movie_id=?
            """,
            (call.from_user.id, movie["id"])
        )
        await call.answer("Sevimlilardan o‘chirildi.")
    else:
        await execute(
            """
            INSERT OR IGNORE INTO favorites(user_id, movie_id)
            VALUES(?,?)
            """,
            (call.from_user.id, movie["id"])
        )
        await call.answer("Sevimlilarga qo‘shildi.")


@router.message(F.text)
async def search_movie(message: Message):
    if not message.text or message.text.startswith("/"):
        return

    query = message.text.strip()

    if not query or query in MENU_BUTTONS:
        return

    await execute(
        "INSERT INTO searches(user_id, query) VALUES(?,?)",
        (message.from_user.id, query)
    )

    movie = await fetchone(
        """
        SELECT * FROM movies
        WHERE code=? COLLATE NOCASE
        """,
        (query,)
    )

    if not movie:
        movie = await fetchone(
            """
            SELECT * FROM movies
            WHERE title LIKE ? COLLATE NOCASE
            ORDER BY views DESC
            LIMIT 1
            """,
            (f"%{query}%",)
        )

    if movie:
        await send_movie(message, movie)
    else:
        await message.answer(
            "😕 Kino topilmadi.\n\n"
            "Kino so‘rash uchun /request Kino nomi deb yozing."
        )
