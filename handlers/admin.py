
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
)

from config import ADMIN_IDS
from database import execute, fetchall, fetchone
from keyboards import admin_menu, movies_menu, main_menu

router = Router()


# =========================
# FSM HOLATLARI
# =========================

class AddMovieState(StatesGroup):
    video = State()
    code = State()
    title = State()
    year = State()
    genre = State()
    language = State()
    quality = State()
    category = State()
    description = State()


def is_admin(user_id):
    return user_id in ADMIN_IDS


def skip_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⏭ O‘tkazib yuborish")],
            [KeyboardButton(text="❌ Bekor qilish")]
        ],
        resize_keyboard=True
    )


def cancel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True
    )


# =========================
# ADMIN PANEL
# =========================

@router.message(Command("admin"))
async def admin_command(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    await state.clear()
    await message.answer(
        "👑 <b>ADMIN PANEL</b>\n\nKerakli bo‘limni tanlang:",
        reply_markup=admin_menu()
    )


@router.message(F.text == "🎬 Kinolar", StateFilter(None))
async def movies_section(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "🎬 <b>KINOLAR BO‘LIMI</b>\n\nKerakli amalni tanlang:",
        reply_markup=movies_menu()
    )


@router.message(F.text == "⏪ Orqaga", StateFilter(None))
async def admin_back(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "👑 <b>ADMIN PANEL</b>",
        reply_markup=admin_menu()
    )


@router.message(F.text == "⬅️ Orqaga", StateFilter(None))
async def movies_back(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "👑 <b>ADMIN PANEL</b>",
        reply_markup=admin_menu()
    )


# =========================
# KINO YUKLASH
# =========================

@router.message(F.text == "📥 Kino yuklash", StateFilter(None))
async def add_movie_start(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    await state.clear()
    await state.set_state(AddMovieState.video)

    await message.answer(
        "🎬 Kino videosini yuboring:",
        reply_markup=cancel_keyboard()
    )


@router.message(AddMovieState.video, F.video)
async def add_movie_video(message: Message, state: FSMContext):
    await state.update_data(file_id=message.video.file_id)
    await state.set_state(AddMovieState.code)

    await message.answer(
        "🔢 Kino kodini yuboring:",
        reply_markup=cancel_keyboard()
    )


@router.message(
    AddMovieState.video,
    ~F.video,
    F.text != "❌ Bekor qilish",
    ~F.text.startswith("/")
)
async def invalid_video(message: Message):
    await message.answer("Iltimos, kino videosini yuboring.")


@router.message(AddMovieState.code, F.text)
async def add_movie_code(message: Message, state: FSMContext):
    code = message.text.strip()

    if await fetchone("SELECT id FROM movies WHERE code=?", (code,)):
        await message.answer("❌ Bu kod band. Boshqa kod yuboring.")
        return

    await state.update_data(code=code)
    await state.set_state(AddMovieState.title)

    await message.answer("🎞 Kino nomini yuboring:")


@router.message(AddMovieState.title, F.text)
async def add_movie_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await state.set_state(AddMovieState.year)

    await message.answer("📅 Kino yilini yozing yoki o‘tkazib yuboring:",
                         reply_markup=skip_keyboard())


@router.message(AddMovieState.year, F.text)
async def add_movie_year(message: Message, state: FSMContext):
    value = message.text.strip()

    if value == "❌ Bekor qilish":
        return await cancel_add_movie(message, state)

    year = None
    if value != "⏭ O‘tkazib yuborish":
        if not value.isdigit():
            await message.answer("Yilni raqam bilan yozing yoki o‘tkazib yuboring.")
            return
        year = int(value)

    await state.update_data(year=year)
    await state.set_state(AddMovieState.genre)
    await message.answer("🎭 Janrni yozing yoki o‘tkazib yuboring:",
                         reply_markup=skip_keyboard())


@router.message(AddMovieState.genre, F.text)
async def add_movie_genre(message: Message, state: FSMContext):
    value = message.text.strip()
    if value == "❌ Bekor qilish":
        return await cancel_add_movie(message, state)

    await state.update_data(
        genre=None if value == "⏭ O‘tkazib yuborish" else value
    )
    await state.set_state(AddMovieState.language)
    await message.answer("🌐 Kino tilini yozing yoki o‘tkazib yuboring:")


@router.message(AddMovieState.language, F.text)
async def add_movie_language(message: Message, state: FSMContext):
    value = message.text.strip()
    if value == "❌ Bekor qilish":
        return await cancel_add_movie(message, state)

    await state.update_data(
        language=None if value == "⏭ O‘tkazib yuborish" else value
    )
    await state.set_state(AddMovieState.quality)
    await message.answer("🎞 Sifatini yozing yoki o‘tkazib yuboring:")


@router.message(AddMovieState.quality, F.text)
async def add_movie_quality(message: Message, state: FSMContext):
    value = message.text.strip()
    if value == "❌ Bekor qilish":
        return await cancel_add_movie(message, state)

    await state.update_data(
        quality=None if value == "⏭ O‘tkazib yuborish" else value
    )
    await state.set_state(AddMovieState.category)
    await message.answer("📂 Kategoriyasini yozing yoki o‘tkazib yuboring:")


@router.message(AddMovieState.category, F.text)
async def add_movie_category(message: Message, state: FSMContext):
    value = message.text.strip()
    if value == "❌ Bekor qilish":
        return await cancel_add_movie(message, state)

    await state.update_data(
        category=None if value == "⏭ O‘tkazib yuborish" else value
    )
    await state.set_state(AddMovieState.description)
    await message.answer("📝 Tavsif yozing yoki o‘tkazib yuboring:")


@router.message(AddMovieState.description, F.text)
async def add_movie_description(message: Message, state: FSMContext):
    value = message.text.strip()

    if value == "❌ Bekor qilish":
        return await cancel_add_movie(message, state)

    description = None if value == "⏭ O‘tkazib yuborish" else value
    data = await state.get_data()

    try:
        await execute(
            """INSERT INTO movies
            (code, title, year, genre, language, quality,
             description, file_id, category)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data["code"],
                data["title"],
                data.get("year"),
                data.get("genre"),
                data.get("language"),
                data.get("quality"),
                description,
                data["file_id"],
                data.get("category")
            )
        )

        await state.clear()
        await message.answer(
            "✅ <b>Kino muvaffaqiyatli yuklandi!</b>",
            reply_markup=movies_menu()
        )

    except Exception as error:
        await state.clear()
        await message.answer(
            f"❌ Kinoni saqlashda xatolik yuz berdi.\n{error}",
            reply_markup=movies_menu()
        )


# =========================
# BEKOR QILISH
# =========================

@router.message(F.text == "❌ Bekor qilish")
async def cancel_add_movie(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    await state.clear()
    await message.answer(
        "❌ Amal bekor qilindi.",
        reply_markup=movies_menu()
    )


@router.message(Command("cancel"))
async def cancel_command(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    await state.clear()
    await message.answer(
        "Amal bekor qilindi.",
        reply_markup=admin_menu()
    )


# =========================
# KINOLAR RO‘YXATI
# =========================

@router.message(F.text == "📋 Kinolar ro‘yxati", StateFilter(None))
async def movie_list(message: Message):
    if not is_admin(message.from_user.id):
        return

    movies = await fetchall(
        "SELECT code, title, year FROM movies ORDER BY id DESC"
    )

    if not movies:
        await message.answer("Hozircha kinolar mavjud emas.")
        return

    page_size = 10
    total = len(movies)

    for start in range(0, total, page_size):
        page = movies[start:start + page_size]

        text = (
            f"📋 <b>Kinolar ro‘yxati "
            f"({start + 1}–{start + len(page)}/{total})</b>\n\n"
        )

        for movie in page:
            text += (
                f"🎬 {movie['title']}\n"
                f"🔢 Kod: <code>{movie['code']}</code>\n"
                f"📅 Yil: {movie['year'] or 'Noma’lum'}\n\n"
            )

        await message.answer(text)


# =========================
# STATISTIKA
# =========================

@router.message(F.text == "📊 Statistika", StateFilter(None))
async def statistics(message: Message):
    if not is_admin(message.from_user.id):
        return

    users = await fetchone("SELECT COUNT(*) AS total FROM users")
    movies = await fetchone("SELECT COUNT(*) AS total FROM movies")

    await message.answer(
        "📊 <b>BOT STATISTIKASI</b>\n\n"
        f"👥 Foydalanuvchilar: {users['total']}\n"
        f"🎬 Kinolar: {movies['total']}"
    )


# =========================
# BOSHQA ADMIN BO‘LIMLARI
# =========================

@router.message(StateFilter(None), F.text.in_({
    "🔐 Kanallar",
    "📨 Xabar yuborish",
    "👥 Foydalanuvchilar",
    "📥 Zayavkalar",
    "🎨 Dizayn",
    "⚙️ Sozlamalar",
    "✉️ Kino so‘rovlari"
}))
async def other_admin_sections(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "Bu bo‘limni keyingi bosqichda sozlaymiz."
    )


# =========================
# KINO BO‘LIMLARI
# =========================

@router.message(StateFilter(None), F.text.in_({
    "📦 Ko‘p kino yuklash",
    "📝 Kino tahrirlash",
    "🗑 Kino o‘chirish",
    "👑 Premium kinolar",
    "🌍 Ommaviy kinolar",
    "🎨 Kino uslubi"
}))
async def other_movie_sections(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "Bu funksiya keyingi bosqichda qo‘shiladi."
    )
