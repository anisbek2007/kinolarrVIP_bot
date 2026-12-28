
from datetime import datetime, timedelta
import os
import aiosqlite

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    FSInputFile
)

from config import ADMIN_IDS, DATABASE_PATH
from database import execute, fetchall, fetchone
from keyboards import main_menu

router = Router()


def is_admin(user_id):
    return user_id in ADMIN_IDS


def admin_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📊 Statistika"),
                KeyboardButton(text="🎬 Kinolar")
            ],
            [
                KeyboardButton(text="👥 Foydalanuvchilar"),
                KeyboardButton(text="📩 So‘rovlar")
            ],
            [
                KeyboardButton(text="➕ Kino qo‘shish"),
                KeyboardButton(text="📢 Xabar yuborish")
            ],
            [
                KeyboardButton(text="👑 Premium boshqaruvi"),
                KeyboardButton(text="💾 Baza nusxasi")
            ],
            [
                KeyboardButton(text="🏠 Bosh menyu")
            ]
        ],
        resize_keyboard=True
    )


@router.message(Command("admin"))
async def admin_help(message: Message):
    if not is_admin(message.from_user.id):
        return await message.answer("⛔ Sizda admin ruxsati yo‘q.")

    await message.answer(
        "👑 <b>KINOLARR VIP — ADMIN PANEL</b>\n\n"
        "Kerakli bo‘limni pastdagi tugmalardan tanlang.",
        reply_markup=admin_menu()
    )


ADMIN_BUTTONS = [
    "📊 Statistika",
    "🎬 Kinolar",
    "👥 Foydalanuvchilar",
    "📩 So‘rovlar",
    "➕ Kino qo‘shish",
    "📢 Xabar yuborish",
    "👑 Premium boshqaruvi",
    "💾 Baza nusxasi",
    "🏠 Bosh menyu"
]


@router.message(F.text.in_(ADMIN_BUTTONS))
async def admin_buttons(message: Message):
    if not is_admin(message.from_user.id):
        return

    action = message.text

    if action == "📊 Statistika":
        users = await fetchone("SELECT COUNT(*) AS n FROM users")
        movies = await fetchone("SELECT COUNT(*) AS n FROM movies")
        today = await fetchone(
            "SELECT COUNT(*) AS n FROM users WHERE date(joined_at)=date('now')"
        )

        await message.answer(
            "📊 <b>BOT STATISTIKASI</b>\n\n"
            f"👥 Jami foydalanuvchilar: {users['n']}\n"
            f"🆕 Bugun qo‘shilganlar: {today['n']}\n"
            f"🎬 Jami kinolar: {movies['n']}"
        )

    elif action == "🎬 Kinolar":
        movies = await fetchall(
            "SELECT code, title, year FROM movies ORDER BY id DESC LIMIT 10"
        )

        if not movies:
            return await message.answer("Hozircha kinolar mavjud emas.")

        result = "🎬 <b>OXIRGI 10 TA KINO</b>\n\n"

        for movie in movies:
            result += (
                f"🔹 {movie['title']} ({movie.get('year') or '—'})\n"
                f"🔢 Kod: <code>{movie['code']}</code>\n\n"
            )

        await message.answer(result)

    elif action == "👥 Foydalanuvchilar":
        users = await fetchall(
            "SELECT user_id, full_name, username FROM users "
            "ORDER BY joined_at DESC LIMIT 10"
        )

        if not users:
            return await message.answer("Foydalanuvchilar mavjud emas.")

        result = "👥 <b>OXIRGI 10 TA FOYDALANUVCHI</b>\n\n"

        for user in users:
            result += (
                f"👤 {user['full_name'] or 'Nomsiz'}\n"
                f"🆔 ID: <code>{user['user_id']}</code>\n\n"
            )

        await message.answer(result)

    elif action == "📩 So‘rovlar":
        requests = await fetchall(
            "SELECT user_id, request, created_at FROM requests "
            "ORDER BY id DESC LIMIT 10"
        )

        if not requests:
            return await message.answer("📭 Hozircha kino so‘rovlari yo‘q.")

        result = "📩 <b>OXIRGI KINO SO‘ROVLARI</b>\n\n"

        for item in requests:
            result += (
                f"🎬 {item['request']}\n"
                f"👤 ID: <code>{item['user_id']}</code>\n"
                f"🕒 {item['created_at']}\n\n"
            )

        await message.answer(result)

    elif action == "➕ Kino qo‘shish":
        await message.answer(
            "➕ <b>KINO QO‘SHISH</b>\n\n"
            "Quyidagi formatdan foydalaning:\n\n"
            "<code>/addmovie kod | nom | yil | janr | til | sifat | "
            "kategoriya | poster_url | tavsif | video_file_id</code>"
        )

    elif action == "📢 Xabar yuborish":
        await message.answer(
            "📢 <b>BARCHA FOYDALANUVCHILARGA XABAR</b>\n\n"
            "Format:\n"
            "<code>/broadcast Xabaringiz</code>"
        )

    elif action == "👑 Premium boshqaruvi":
        await message.answer(
            "👑 <b>PREMIUM BOSHQARUVI</b>\n\n"
            "Premium berish:\n"
            "<code>/premium user_id kun</code>\n\n"
            "Premiumni bekor qilish:\n"
            "<code>/unpremium user_id</code>"
        )

    elif action == "💾 Baza nusxasi":
        await message.answer(
            "💾 Baza nusxasini olish:\n"
            "<code>/exportdb</code>"
        )

    elif action == "🏠 Bosh menyu":
        await message.answer(
            "🏠 Asosiy menyu",
            reply_markup=main_menu()
        )


@router.message(Command("addmovie"))
async def add_movie(message: Message):
    if not is_admin(message.from_user.id):
        return

    parts = [
        part.strip()
        for part in message.text.partition(" ")[2].split("|")
    ]

    if len(parts) < 10:
        return await message.answer(
            "Format:\n"
            "/addmovie kod | nom | yil | janr | til | sifat | "
            "kategoriya | poster_url | tavsif | video_file_id"
        )

    code, title, year, genre, language, quality, category, poster, description, file_id = parts[:10]

    try:
        year_value = int(year) if year else None

        await execute(
            "INSERT INTO movies(code,title,year,genre,language,quality,"
            "category,poster,description,file_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                code, title, year_value, genre, language, quality,
                category, poster or None, description, file_id or None
            )
        )

        await message.answer(
            f"✅ Kino muvaffaqiyatli qo‘shildi!\n"
            f"🎬 {title}\n🔢 Kod: <code>{code}</code>"
        )

    except Exception:
        await message.answer(
            "❌ Kino qo‘shilmadi. Kod takrorlangan yoki ma'lumot noto‘g‘ri."
        )


@router.message(Command("delmovie"))
async def delete_movie(message: Message):
    if not is_admin(message.from_user.id):
        return

    code = message.text.partition(" ")[2].strip()

    if not code:
        return await message.answer("Format: /delmovie kod")

    movie = await fetchone("SELECT id FROM movies WHERE code=?", (code,))

    if not movie:
        return await message.answer("❌ Bunday kodli kino topilmadi.")

    await execute("DELETE FROM favorites WHERE movie_id=?", (movie["id"],))
    await execute("DELETE FROM movies WHERE id=?", (movie["id"],))

    await message.answer("✅ Kino o‘chirildi.")


@router.message(Command("stats"))
async def stats(message: Message):
    if not is_admin(message.from_user.id):
        return

    users = await fetchone("SELECT COUNT(*) AS n FROM users")
    movies = await fetchone("SELECT COUNT(*) AS n FROM movies")
    today = await fetchone(
        "SELECT COUNT(*) AS n FROM users WHERE date(joined_at)=date('now')"
    )

    await message.answer(
        "📊 <b>STATISTIKA</b>\n\n"
        f"👥 Foydalanuvchilar: {users['n']}\n"
        f"🆕 Bugun qo‘shilgan: {today['n']}\n"
        f"🎬 Kinolar: {movies['n']}"
    )


@router.message(Command("premium"))
async def grant_premium(message: Message):
    if not is_admin(message.from_user.id):
        return

    try:
        _, user_id, days = message.text.split()
        user_id = int(user_id)
        days = int(days)

        if days <= 0:
            raise ValueError

        user = await fetchone(
            "SELECT user_id FROM users WHERE user_id=?", (user_id,)
        )

        if not user:
            return await message.answer("❌ Foydalanuvchi topilmadi.")

        expiry = (
            datetime.utcnow() + timedelta(days=days)
        ).strftime("%Y-%m-%d %H:%M:%S")

        await execute(
            "UPDATE users SET premium_until=? WHERE user_id=?",
            (expiry, user_id)
        )

        await message.answer("✅ Premium muddati yangilandi.")

    except Exception:
        await message.answer("Format: /premium user_id kun")


@router.message(Command("unpremium"))
async def revoke_premium(message: Message):
    if not is_admin(message.from_user.id):
        return

    try:
        user_id = int(message.text.split()[1])

        await execute(
            "UPDATE users SET premium_until=NULL WHERE user_id=?",
            (user_id,)
        )

        await message.answer("✅ Premium bekor qilindi.")

    except Exception:
        await message.answer("Format: /unpremium user_id")


@router.message(Command("broadcast"))
async def broadcast(message: Message):
    if not is_admin(message.from_user.id):
        return

    body = message.text.partition(" ")[2].strip()

    if not body:
        return await message.answer("Format: /broadcast xabar")

    users = await fetchall("SELECT user_id FROM users")
    sent = 0
    failed = 0

    for row in users:
        try:
            await message.bot.send_message(row["user_id"], body)
            sent += 1
        except Exception:
            failed += 1

    await message.answer(
        f"📢 Xabar yuborish yakunlandi.\n"
        f"✅ Yuborildi: {sent}\n"
        f"❌ Yuborilmadi: {failed}"
    )


@router.message(Command("exportdb"))
async def export_database(message: Message):
    if not is_admin(message.from_user.id):
        return

    backup_path = "/tmp/kinolar_backup.db"

    try:
        async with aiosqlite.connect(DATABASE_PATH) as source:
            async with aiosqlite.connect(backup_path) as backup:
                await source.backup(backup)

        document = FSInputFile(
            backup_path,
            filename="kinolar_backup.db"
        )

        await message.answer_document(
            document,
            caption="✅ Ma'lumotlar bazasi zaxira nusxasi"
        )

    except Exception as error:
        await message.answer(f"❌ Xatolik: {error}")

    finally:
        if os.path.exists(backup_path):
            os.remove(backup_path)
