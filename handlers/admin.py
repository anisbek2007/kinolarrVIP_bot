
from datetime import datetime, timedelta
from html import escape
import os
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


# =====================================
# 👑 ADMIN VA KINO YUKLASH HOLATLARI
# =====================================

def is_admin(user_id):
    return user_id in ADMIN_IDS


class AddMovieState(StatesGroup):
    video = State()
    code = State()
    title = State()
    description = State()
    visibility = State()


# =====================================
# 💎 PREMIUM ADMIN PANEL
# =====================================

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
                text="👑 PREMIUMGA YUKLASH",
                callback_data="movie_visibility:premium"
            )
        ],
        [
            InlineKeyboardButton(
                text="🌍 BARCHAGA YUKLASH",
                callback_data="movie_visibility:all"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ BEKOR QILISH",
                callback_data="movie_visibility:cancel"
            )
        ]
    ])


def upload_cancel_text():
    return "\n\n❌ Bekor qilish: /cancel"


# =====================================
# 👑 ADMIN PANEL
# =====================================

@router.message(Command("admin"))
async def admin_help(message: Message):
    if not is_admin(message.from_user.id):
        return await message.answer("⛔ Sizda admin ruxsati yo‘q.")

    await message.answer(
        "👑 <b>KINOLARR VIP</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "💎 <b>PREMIUM ADMIN PANEL</b>\n\n"
        "Assalomu alaykum, administrator!\n"
        "Boshqaruv bo‘limini tanlang.\n"
        "━━━━━━━━━━━━━━━━━━",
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
        premium = await fetchone(
            "SELECT COUNT(*) AS n FROM users "
            "WHERE premium_until IS NOT NULL "
            "AND premium_until > datetime('now')"
        )

        await message.answer(
            "📊 <b>KINOLARR VIP — STATISTIKA</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"👥 Jami foydalanuvchilar: <b>{users['n']}</b>\n"
            f"🆕 Bugun qo‘shilganlar: <b>{today['n']}</b>\n"
            f"🎬 Jami kinolar: <b>{movies['n']}</b>\n"
            f"👑 Premium foydalanuvchilar: <b>{premium['n']}</b>\n\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "💎 <i>Bot statistikasi</i>"
        )

    elif action == "🎬 Kinolar":
        movies = await fetchall(
            "SELECT code, title, year, is_premium FROM movies "
            "ORDER BY id DESC LIMIT 10"
        )

        if not movies:
            return await message.answer("📭 Hozircha kinolar mavjud emas.")

        result = (
            "🎬 <b>KINOLARR VIP — KINO ARXIVI</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
        )

        for movie in movies:
            access = (
                "👑 Premium"
                if movie.get("is_premium")
                else "🌍 Hamma uchun"
            )
            result += (
                f"🎥 <b>{escape(str(movie['title']))}</b>\n"
                f"🔢 Kod: <code>{escape(str(movie['code']))}</code>\n"
                f"📅 Yil: {movie.get('year') or '—'}\n"
                f"📤 {access}\n"
                "━━━━━━━━━━━━━━━━━━\n"
            )

        await message.answer(result)

    elif action == "👥 Foydalanuvchilar":
        users = await fetchall(
            "SELECT user_id, full_name, username FROM users "
            "ORDER BY joined_at DESC LIMIT 10"
        )

        if not users:
            return await message.answer("📭 Foydalanuvchilar mavjud emas.")

        result = "👥 <b>OXIRGI FOYDALANUVCHILAR</b>\n━━━━━━━━━━━━━━━━━━\n\n"

        for user in users:
            result += (
                f"👤 {escape(str(user['full_name'] or 'Nomsiz'))}\n"
                f"🆔 ID: <code>{user['user_id']}</code>\n"
                "━━━━━━━━━━━━━━━━━━\n"
            )

        await message.answer(result)

    elif action == "📩 So‘rovlar":
        requests = await fetchall(
            "SELECT user_id, request, created_at FROM requests "
            "ORDER BY id DESC LIMIT 10"
        )

        if not requests:
            return await message.answer("📭 Hozircha kino so‘rovlari yo‘q.")

        result = "📩 <b>KINO SO‘ROVLARI</b>\n━━━━━━━━━━━━━━━━━━\n\n"

        for item in requests:
            result += (
                f"🎬 {escape(str(item['request']))}\n"
                f"👤 ID: <code>{item['user_id']}</code>\n"
                f"🕒 {item['created_at']}\n"
                "━━━━━━━━━━━━━━━━━━\n"
            )

        await message.answer(result)

    elif action == "➕ Kino qo‘shish":
        await state.clear()
        await state.set_state(AddMovieState.video)

        await message.answer(
            "👑 <b>KINOLARR VIP — YANGI KINO</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "🎬 <b>1-BOSQICH: VIDEO YUKLASH</b>\n\n"
            "📹 Kino videosini menga yuboring.\n\n"
            "Keyingi bosqichda kino kodini o‘zingiz kiritasiz."
            + upload_cancel_text()
        )

    elif action == "📢 Xabar yuborish":
        await message.answer(
            "📢 <b>OMMAVIY XABAR YUBORISH</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "Barcha foydalanuvchilarga xabar yuborish:\n\n"
            "<code>/broadcast Xabaringiz</code>"
        )

    elif action == "👑 Premium boshqaruvi":
        await message.answer(
            "👑 <b>PREMIUM BOSHQARUVI</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            "💎 Premium berish:\n"
            "<code>/premium user_id kun</code>\n\n"
            "🚫 Premiumni bekor qilish:\n"
            "<code>/unpremium user_id</code>"
        )

    elif action == "💾 Baza nusxasi":
        await message.answer(
            "💾 <b>MA’LUMOTLAR BAZASI</b>\n\n"
            "Zaxira nusxasini olish uchun:\n"
            "<code>/exportdb</code>"
        )

    elif action == "🏠 Bosh menyu":
        await state.clear()
        await message.answer(
            "🏠 Asosiy menyuga qaytdingiz.",
            reply_markup=main_menu()
        )


# =====================================
# 🎬 KINO YUKLASH TIZIMI
# =====================================

@router.message(Command("cancel"))
async def cancel_movie_upload(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    await state.clear()

    await message.answer(
        "❌ <b>KINO YUKLASH BEKOR QILINDI</b>\n\n"
        "Admin panelga qaytishingiz mumkin.",
        reply_markup=admin_menu()
    )


# 1. VIDEO QABUL QILISH

@router.message(AddMovieState.video)
async def receive_movie_video(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    if not message.video:
        return await message.answer(
            "⚠️ Iltimos, kinoni Telegram VIDEO shaklida yuboring."
        )

    await state.update_data(file_id=message.video.file_id)
    await state.set_state(AddMovieState.code)

    await message.answer(
        "✅ <b>VIDEO QABUL QILINDI!</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "🔢 <b>2-BOSQICH: KINO KODI</b>\n\n"
        "Endi kino uchun maxsus raqamli kod kiriting.\n\n"
        "Masalan: <code>12345</code>\n\n"
        "⚠️ Kod faqat raqamlardan iborat bo‘lishi kerak."
        + upload_cancel_text()
    )


# 2. KINO KODINI QABUL QILISH

@router.message(AddMovieState.code)
async def receive_movie_code(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    code = (message.text or "").strip()

    if not code.isdigit() or not (1 <= len(code) <= 12):
        return await message.answer(
            "⚠️ <b>Noto‘g‘ri kod!</b>\n\n"
            "Faqat 1–12 xonali raqam kiriting.\n"
            "Masalan: <code>12345</code>"
        )

    existing = await fetchone(
        "SELECT id FROM movies WHERE code=?",
        (code,)
    )

    if existing:
        return await message.answer(
            "❌ <b>BU KOD BAND!</b>\n\n"
            f"🔢 <code>{escape(code)}</code> kodi avval ishlatilgan.\n"
            "Boshqa raqamli kod kiriting."
        )

    await state.update_data(code=code)
    await state.set_state(AddMovieState.title)

    await message.answer(
        "✅ <b>KINO KODI QABUL QILINDI!</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "📝 <b>3-BOSQICH: KINO NOMI</b>\n\n"
        "Kino nomini kiriting."
    )


# 3. KINO NOMINI QABUL QILISH

@router.message(AddMovieState.title)
async def receive_movie_title(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    title = (message.text or "").strip()

    if not title or title.startswith("/"):
        return await message.answer(
            "⚠️ Iltimos, kino nomini matn shaklida kiriting."
        )

    await state.update_data(title=title)
    await state.set_state(AddMovieState.description)

    await message.answer(
        "✅ <b>KINO NOMI SAQLANDI!</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "📄 <b>4-BOSQICH: KINO TAVSIFI</b>\n\n"
        "Kino haqida qisqacha ma’lumot yozing."
    )


# 4. TAVSIFNI QABUL QILISH

@router.message(AddMovieState.description)
async def receive_movie_description(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    description = (message.text or "").strip()

    if not description or description.startswith("/"):
        return await message.answer(
            "⚠️ Iltimos, kino tavsifini matn shaklida kiriting."
        )

    await state.update_data(description=description)
    await state.set_state(AddMovieState.visibility)

    data = await state.get_data()

    await message.answer(
        "👑 <b>KINO MA’LUMOTLARI TAYYOR!</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"🎬 Nomi: <b>{escape(data['title'])}</b>\n"
        f"🔢 Kodi: <code>{escape(data['code'])}</code>\n\n"
        "📤 <b>5-BOSQICH: YUKLASH TURINI TANLANG</b>\n\n"
        "Kinoni qaysi foydalanuvchilar ko‘ra olsin?",
        reply_markup=movie_visibility_keyboard()
    )


# 5. KINO SAQLASH

@router.callback_query(
    AddMovieState.visibility,
    F.data.startswith("movie_visibility:")
)
async def save_movie_visibility(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return await call.answer("⛔ Ruxsat yo‘q.", show_alert=True)

    choice = call.data.split(":")[1]

    if choice == "cancel":
        await state.clear()
        await call.message.edit_text(
            "❌ <b>KINO YUKLASH BEKOR QILINDI.</b>"
        )
        await call.answer()
        return

    data = await state.get_data()

    if choice not in ("premium", "all"):
        return await call.answer("Noto‘g‘ri tanlov.", show_alert=True)

    is_premium = 1 if choice == "premium" else 0

    try:
        # Kod boshqa admin tomonidan band qilinmaganini qayta tekshiramiz.
        existing = await fetchone(
            "SELECT id FROM movies WHERE code=?",
            (data["code"],)
        )

        if existing:
            await state.set_state(AddMovieState.code)
            await call.message.edit_text(
                "❌ <b>BU KOD BAND BO‘LIB QOLDI!</b>\n\n"
                "Iltimos, boshqa raqamli kod yuboring."
            )
            await call.answer()
            return

        await execute(
            """
            INSERT INTO movies
            (code, title, description, file_id, is_premium)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                data["code"],
                data["title"],
                data["description"],
                data["file_id"],
                is_premium
            )
        )

        await state.clear()

        visibility = (
            "👑 Faqat Premium obunachilar"
            if is_premium
            else "🌍 Barcha foydalanuvchilar"
        )

        await call.message.edit_text(
            "🎉 <b>KINO MUVAFFAQIYATLI YUKLANDI!</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"🎬 <b>{escape(data['title'])}</b>\n"
            f"🔢 Kino kodi: <code>{escape(data['code'])}</code>\n"
            f"📤 Ko‘rinishi: {visibility}\n\n"
            "✅ Kino bazaga saqlandi.\n"
            "💎 KINOLARR VIP"
        )

    except Exception:
        await state.clear()
        await call.message.edit_text(
            "❌ <b>KINO SAQLASHDA XATOLIK!</b>\n\n"
            "Qaytadan urinib ko‘ring yoki Render loglarini tekshiring."
        )

    await call.answer()


# =====================================
# 🛠 ESKI ADMIN BUYRUQLARI
# =====================================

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

    if not code.isdigit():
        return await message.answer("❌ Kino kodi faqat raqam bo‘lishi kerak.")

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
            "✅ <b>KINO QO‘SHILDI!</b>\n\n"
            f"🎬 {escape(title)}\n"
            f"🔢 Kod: <code>{escape(code)}</code>"
        )

    except Exception:
        await message.answer(
            "❌ Kino qo‘shilmadi. Kod takrorlangan yoki ma’lumot noto‘g‘ri."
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
        "📢 <b>XABAR YUBORISH YAKUNLANDI</b>\n\n"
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
            caption="💾 <b>KINOLARR VIP — BAZA ZAXIRA NUSXASI</b>"
        )

    except Exception as error:
        await message.answer(f"❌ Xatolik: {escape(str(error))}")

    finally:
        if os.path.exists(backup_path):
            os.remove(backup_path)
