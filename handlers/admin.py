
from datetime import datetime, timedelta
import os
import secrets
import aiosqlite

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile
)

from config import ADMIN_IDS, DATABASE_PATH
from database import execute, fetchall, fetchone
from keyboards import main_menu

router = Router()


# ==============================
# ADMIN VA KINO YUKLASH HOLATLARI
# ==============================

def is_admin(user_id):
    return user_id in ADMIN_IDS


class AddMovieState(StatesGroup):
    video = State()
    title = State()
    description = State()
    visibility = State()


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


def movie_visibility_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="👑 Premiumga yuklash",
                callback_data="movie_visibility:premium"
            )
        ],
        [
            InlineKeyboardButton(
                text="🌍 Hammaga yuklash",
                callback_data="movie_visibility:all"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ Bekor qilish",
                callback_data="movie_visibility:cancel"
            )
        ]
    ])


# ==============================
# ADMIN PANEL
# ==============================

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


@router.message(StateFilter(None), F.text.in_(ADMIN_BUTTONS))
async def admin_buttons(message: Message, state: FSMContext):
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
            "SELECT code, title, year, is_premium FROM movies "
            "ORDER BY id DESC LIMIT 10"
        )

        if not movies:
            return await message.answer("Hozircha kinolar mavjud emas.")

        result = "🎬 <b>OXIRGI 10 TA KINO</b>\n\n"

        for movie in movies:
            access = "👑 Premium" if movie.get("is_premium") else "🌍 Hamma uchun"
            result += (
                f"🔹 {movie['title']} ({movie.get('year') or '—'})\n"
                f"🔢 Kod: <code>{movie['code']}</code>\n"
                f"📤 {access}\n\n"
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
        await state.clear()
        await state.set_state(AddMovieState.video)

        await message.answer(
            "🎬 <b>KINO YUKLASH</b>\n\n"
            "1️⃣ Avval kino videosini yuboring.\n\n"
            "Bekor qilish uchun /cancel yuboring."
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
        await state.clear()
        await message.answer(
            "🏠 Asosiy menyu",
            reply_markup=main_menu()
        )


# ==============================
# KINO YUKLASH FSM
# ==============================

@router.message(Command("cancel"))
async def cancel_movie_upload(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    await state.clear()
    await message.answer(
        "❌ Kino yuklash bekor qilindi.",
        reply_markup=admin_menu()
    )


@router.message(AddMovieState.video)
async def receive_movie_video(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    if not message.video:
        return await message.answer(
            "❗ Iltimos, kino videosini video shaklida yuboring."
        )

    await state.update_data(file_id=message.video.file_id)
    await state.set_state(AddMovieState.title)

    await message.answer("✍️ 2️⃣ Endi kino nomini kiriting:")


@router.message(AddMovieState.title)
async def receive_movie_title(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    title = (message.text or "").strip()

    if not title or title.startswith("/"):
        return await message.answer("❗ Kino nomini matn shaklida kiriting.")

    await state.update_data(title=title)
    await state.set_state(AddMovieState.description)

    await message.answer("📝 3️⃣ Kino haqida ma'lumot (tavsif) kiriting:")


@router.message(AddMovieState.description)
async def receive_movie_description(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    description = (message.text or "").strip()

    if not description or description.startswith("/"):
        return await message.answer("❗ Kino tavsifini matn shaklida kiriting.")

    await state.update_data(description=description)
    await state.set_state(AddMovieState.visibility)

    await message.answer(
        "📤 4️⃣ Kinoni qayerga yuklaymiz?",
        reply_markup=movie_visibility_keyboard()
    )


@router.callback_query(
    AddMovieState.visibility,
    F.data.startswith("movie_visibility:")
)
async def save_movie_visibility(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return await call.answer("Ruxsat yo‘q.", show_alert=True)

    choice = call.data.split(":")[1]

    if choice == "cancel":
        await state.clear()
        await call.message.edit_text("❌ Kino yuklash bekor qilindi.")
        await call.answer()
        return

    data = await state.get_data()

    code = str(secrets.randbelow(900000) + 100000)

    while await fetchone("SELECT id FROM movies WHERE code=?", (code,)):
        code = str(secrets.randbelow(900000) + 100000)

    is_premium = 1 if choice == "premium" else 0

    try:
        await execute(
            """
            INSERT INTO movies
            (code, title, description, file_id, is_premium)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                code,
                data["title"],
                data["description"],
                data["file_id"],
                is_premium
            )
        )

        await state.clear()

        visibility = (
            "👑 Faqat Premium foydalanuvchilar"
            if is_premium
            else "🌍 Barcha foydalanuvchilar"
        )

        await call.message.edit_text(
            "✅ <b>KINO MUVAFFAQIYATLI YUKLANDI!</b>\n\n"
            f"🎬 Nomi: {data['title']}\n"
            f"🔢 Kodi: <code>{code}</code>\n"
            f"📤 Ko‘rinishi: {visibility}"
        )

    except Exception:
        await state.clear()
        await call.message.edit_text(
            "❌ Kino saqlashda xatolik yuz berdi."
        )

    await call.answer()


# ==============================
# ESKI BUYRUQLAR
# ==============================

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
