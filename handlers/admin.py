
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup,
    InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
)

from config import ADMIN_IDS
from database import execute, fetchall, fetchone
from keyboards import main_menu, admin_menu, movies_menu, cancel_menu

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


class BulkMovieState(StatesGroup):
    video = State()
    code = State()
    title = State()
    year = State()
    genre = State()
    language = State()
    quality = State()
    category = State()
    description = State()

class DeleteMovieState(StatesGroup):
    code = State()


class EditMovieState(StatesGroup):
    code = State()
    field = State()
    value = State()


# =========================
# YORDAMCHI FUNKSIYALAR
# =========================

def is_admin(user_id):
    return user_id in ADMIN_IDS


def movie_visibility(value):
    return "👑 Premium" if value else "🌍 Ommaviy"


def visibility_keyboard(prefix):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🌍 Ommaviy kino",
            callback_data=f"{prefix}:all"
        )],
        [InlineKeyboardButton(
            text="👑 Premium kino",
            callback_data=f"{prefix}:premium"
        )],
        [InlineKeyboardButton(
            text="❌ Bekor qilish",
            callback_data=f"{prefix}:cancel"
        )]
    ])


def skip_keyboard(prefix):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⏭ O‘tkazib yuborish")],
            [KeyboardButton(text="❌ Bekor qilish")]
        ],
        resize_keyboard=True
    )


def edit_fields_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🎬 Nomi",
                callback_data="edit_field:title"
            ),
            InlineKeyboardButton(
                text="📝 Tavsifi",
                callback_data="edit_field:description"
            )
        ],
        [
            InlineKeyboardButton(
                text="📅 Yili",
                callback_data="edit_field:year"
            ),
            InlineKeyboardButton(
                text="🎭 Janri",
                callback_data="edit_field:genre"
            )
        ],
        [
            InlineKeyboardButton(
                text="🌐 Tili",
                callback_data="edit_field:language"
            ),
            InlineKeyboardButton(
                text="🎞 Sifati",
                callback_data="edit_field:quality"
            )
        ],
        [
            InlineKeyboardButton(
                text="📂 Kategoriyasi",
                callback_data="edit_field:category"
            )
        ]
    ])


async def save_movie(data, is_premium):
    await execute(
        """
        INSERT INTO movies(
            code, title, description, file_id, is_premium
        )
        VALUES(?,?,?,?,?)
        """,
        (
            data["code"],
            data["title"],
            data["description"],
            data["file_id"],
            is_premium
        )
    )


async def show_movies(message, page=0, filter_type="all"):
    limit = 10
    offset = page * limit

    where = ""
    if filter_type == "premium":
        where = "WHERE is_premium=1"
    elif filter_type == "public":
        where = "WHERE is_premium=0"

    count_row = await fetchone(
        f"SELECT COUNT(*) AS total FROM movies {where}"
    )
    total = count_row["total"] if count_row else 0

    rows = await fetchall(
        f"""
        SELECT id, code, title, is_premium
        FROM movies {where}
        ORDER BY id DESC
        LIMIT ? OFFSET ?
        """,
        (limit, offset)
    )

    if not rows:
        return await message.answer(
            "📭 Bu bo‘limda kinolar mavjud emas."
        )

    text = (
        "📋 <b>Kinolar ro‘yxati</b>\n"
        f"📄 Sahifa: {page + 1}\n"
        f"🎬 Jami: {total}\n\n"
    )

    buttons = []

    for movie in rows:
        text += (
            f"🎬 <b>{movie['title']}</b>\n"
            f"🔢 Kod: <code>{movie['code']}</code>\n"
            f"{movie_visibility(movie['is_premium'])}\n\n"
        )

        if filter_type != "all":
            buttons.append([
                InlineKeyboardButton(
                    text=f"🔁 {movie['code']} — turini almashtirish",
                    callback_data=(
                        f"movie_toggle:{movie['id']}:{page}:{filter_type}"
                    )
                )
            ])

    navigation = []

    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Oldingi",
                callback_data=f"movie_list:{page - 1}:{filter_type}"
            )
        )

    if offset + limit < total:
        navigation.append(
            InlineKeyboardButton(
                text="Keyingi ➡️",
                callback_data=f"movie_list:{page + 1}:{filter_type}"
            )
        )

    if navigation:
        buttons.append(navigation)

    markup = (
        InlineKeyboardMarkup(inline_keyboard=buttons)
        if buttons else None
    )

    await message.answer(text, reply_markup=markup)


async def render_movie_list(call, page, filter_type):
    limit = 10
    page = max(0, page)

    if filter_type == "premium":
        where = "WHERE is_premium=1"
    elif filter_type == "public":
        where = "WHERE is_premium=0"
    else:
        where = ""

    count_row = await fetchone(
        f"SELECT COUNT(*) AS total FROM movies {where}"
    )
    total = count_row["total"] if count_row else 0

    if page * limit >= total and page > 0:
        page = max(0, (total - 1) // limit)

    rows = await fetchall(
        f"""
        SELECT id, code, title, is_premium
        FROM movies {where}
        ORDER BY id DESC
        LIMIT ? OFFSET ?
        """,
        (limit, page * limit)
    )

    if not rows:
        return await call.message.edit_text(
            "📭 Bu bo‘limda kinolar mavjud emas."
        )

    text = (
        "📋 <b>Kinolar ro‘yxati</b>\n"
        f"📄 Sahifa: {page + 1}\n"
        f"🎬 Jami: {total}\n\n"
    )

    buttons = []

    for movie in rows:
        text += (
            f"🎬 <b>{movie['title']}</b>\n"
            f"🔢 Kod: <code>{movie['code']}</code>\n"
            f"{movie_visibility(movie['is_premium'])}\n\n"
        )

        if filter_type != "all":
            buttons.append([
                InlineKeyboardButton(
                    text=f"🔁 {movie['code']} — turini almashtirish",
                    callback_data=(
                        f"movie_toggle:{movie['id']}:{page}:{filter_type}"
                    )
                )
            ])

    navigation = []

    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Oldingi",
                callback_data=f"movie_list:{page - 1}:{filter_type}"
            )
        )

    if (page + 1) * limit < total:
        navigation.append(
            InlineKeyboardButton(
                text="Keyingi ➡️",
                callback_data=f"movie_list:{page + 1}:{filter_type}"
            )
        )

    if navigation:
        buttons.append(navigation)

    markup = (
        InlineKeyboardMarkup(inline_keyboard=buttons)
        if buttons else None
    )

    await call.message.edit_text(text, reply_markup=markup)


# =========================
# BEKOR QILISH
# =========================

@router.message(F.text == "❌ Bekor qilish")
async def cancel_by_button(message: Message, state: FSMContext):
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
        "❌ Amal bekor qilindi.",
        reply_markup=movies_menu()
    )


# =========================
# ADMIN PANELI
# =========================

@router.message(Command("admin"))
async def admin_command(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "👑 <b>KINOLARR VIP — ADMIN PANEL</b>\n\n"
        "Boshqaruv bo‘limini tanlang.",
        reply_markup=admin_menu()
    )


@router.message(StateFilter(None), F.text == "⏪ Orqaga")
async def admin_back(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "🏠 Asosiy menyu",
        reply_markup=main_menu()
    )


@router.message(StateFilter(None), F.text == "⬅️ Orqaga")
async def movies_back(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "👑 Admin panel",
        reply_markup=admin_menu()
    )


@router.message(StateFilter(None), F.text == "🎬 Kinolar")
async def movies_section(message: Message):
    if not is_admin(message.from_user.id):
        return

    await message.answer(
        "🎬 <b>KINOLAR BOSHQARUVI</b>\n\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=movies_menu()
    )


# =========================
# ADMIN BO‘LIMLARI
# =========================

ADMIN_BUTTONS = {
    "📊 Statistika",
    "🔐 Kanallar",
    "📨 Xabar yuborish",
    "👥 Foydalanuvchilar",
    "📥 Zayavkalar",
    "🎨 Dizayn",
    "⚙️ Sozlamalar",
    "✉️ Kino so‘rovlari"
}


@router.message(StateFilter(None), F.text.in_(ADMIN_BUTTONS))
async def admin_sections(message: Message):
    if not is_admin(message.from_user.id):
        return

    if message.text == "📊 Statistika":
        users = await fetchone(
            "SELECT COUNT(*) AS n FROM users"
        )
        movies = await fetchone(
            "SELECT COUNT(*) AS n FROM movies"
        )
        requests = await fetchone(
            "SELECT COUNT(*) AS n FROM requests"
        )

        await message.answer(
            "📊 <b>BOT STATISTIKASI</b>\n\n"
            f"👥 Foydalanuvchilar: {users['n'] if users else 0}\n"
            f"🎬 Kinolar: {movies['n'] if movies else 0}\n"
            f"📩 So‘rovlar: {requests['n'] if requests else 0}"
        )

    elif message.text in ("✉️ Kino so‘rovlari", "📥 Zayavkalar"):
        rows = await fetchall(
            "SELECT * FROM requests ORDER BY id DESC LIMIT 20"
        )

        if not rows:
            return await message.answer(
                "📭 Hozircha so‘rovlar mavjud emas."
            )

        text = "📩 <b>Oxirgi kino so‘rovlari</b>\n\n"

        for row in rows:
            text += (
                f"🆔 {row['id']}\n"
                f"👤 User: {row['user_id']}\n"
                f"🎬 {row['request']}\n\n"
            )

        await message.answer(text)

    elif message.text == "👥 Foydalanuvchilar":
        rows = await fetchall(
            """
            SELECT user_id, full_name, username
            FROM users
            ORDER BY joined_at DESC
            LIMIT 30
            """
        )

        if not rows:
            return await message.answer(
                "Foydalanuvchilar mavjud emas."
            )

        text = "👥 <b>Oxirgi foydalanuvchilar</b>\n\n"

        for user in rows:
            text += (
                f"👤 {user['full_name'] or 'Noma’lum'}\n"
                f"🆔 <code>{user['user_id']}</code>\n\n"
            )

        await message.answer(text)

    else:
        await message.answer(
            "Bu bo‘limning sozlamalari keyingi bosqichda qo‘shiladi."
        )


# =========================
# KINO MENYUSI
# =========================

MOVIE_BUTTONS = {
    "📥 Kino yuklash",
    "📦 Ko‘p kino yuklash",
    "📝 Kino tahrirlash",
    "🗑 Kino o‘chirish",
    "📋 Kinolar ro‘yxati",
    "👑 Premium kinolar",
    "🌍 Ommaviy kinolar",
    "🎨 Kino uslubi"
}


@router.message(StateFilter(None), F.text.in_(MOVIE_BUTTONS))
async def movie_menu_buttons(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    text = message.text

    if text == "📥 Kino yuklash":
        await state.set_state(AddMovieState.video)

        await message.answer(
            "📥 <b>Yangi kino yuklash</b>\n\n"
            "Kino videosini yuboring.",
            reply_markup=cancel_menu()
        )

    elif text == "📦 Ko‘p kino yuklash":
        await state.update_data(saved_count=0)
        await state.set_state(BulkMovieState.video)

        await message.answer(
            "📦 <b>Ko‘p kino yuklash</b>\n\n"
            "Birinchi kino videosini yuboring.",
            reply_markup=bulk_keyboard()
        )

    elif text == "📝 Kino tahrirlash":
        await state.set_state(EditMovieState.code)

        await message.answer(
            "📝 Tahrirlamoqchi bo‘lgan kinoning kodini yuboring.",
            reply_markup=cancel_menu()
        )

    elif text == "🗑 Kino o‘chirish":
        await state.set_state(DeleteMovieState.code)

        await message.answer(
            "🗑 O‘chiriladigan kinoning kodini yuboring.",
            reply_markup=cancel_menu()
        )

    elif text == "📋 Kinolar ro‘yxati":
        await show_movies(message, 0, "all")

    elif text == "👑 Premium kinolar":
        await show_movies(message, 0, "premium")

    elif text == "🌍 Ommaviy kinolar":
        await show_movies(message, 0, "public")

    elif text == "🎨 Kino uslubi":
        setting = await fetchone(
            "SELECT value FROM settings WHERE key=?",
            ("movie_style",)
        )

        current = setting["value"] if setting else "detailed"

        markup = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📋 Batafsil ko‘rinish",
                    callback_data="set_movie_style:detailed"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📄 Ixcham ko‘rinish",
                    callback_data="set_movie_style:compact"
                )
            ]
        ])

        await message.answer(
            "🎨 <b>KINO KARTOCHKASI USLUBI</b>\n\n"
            f"Joriy uslub: "
            f"{'📋 Batafsil' if current == 'detailed' else '📄 Ixcham'}\n\n"
            "Kerakli ko‘rinishni tanlang:",
            reply_markup=markup
        )


# =========================
# KINO USLUBINI SAQLASH
# =========================

@router.callback_query(F.data.startswith("set_movie_style:"))
async def set_movie_style(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return await call.answer(
            "Ruxsat yo‘q",
            show_alert=True
        )

    style = call.data.split(":")[1]

    if style not in ("detailed", "compact"):
        return await call.answer(
            "Noto‘g‘ri uslub.",
            show_alert=True
        )

    await execute(
        """
        INSERT INTO settings(key, value)
        VALUES(?, ?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value
        """,
        ("movie_style", style)
    )

    name = (
        "📋 Batafsil ko‘rinish"
        if style == "detailed"
        else "📄 Ixcham ko‘rinish"
    )

    await call.message.edit_text(
        "✅ <b>Kino uslubi saqlandi!</b>\n\n"
        f"Tanlangan uslub: {name}"
    )

    await call.answer("Uslub saqlandi!")


# =========================
# BITTA KINO YUKLASH
# =========================

@router.message(AddMovieState.video, F.video)
async def add_video(message: Message, state: FSMContext):
    await state.update_data(file_id=message.video.file_id)
    await state.set_state(AddMovieState.code)

    await message.answer("🔢 Kino uchun raqamli kod yuboring.")


@router.message(AddMovieState.code, F.text)
async def add_code(message: Message, state: FSMContext):
    code = message.text.strip()

    if not code.isdigit():
        return await message.answer(
            "❗ Kod faqat raqamlardan iborat bo‘lishi kerak."
        )

    exists = await fetchone(
        "SELECT id FROM movies WHERE code=?",
        (code,)
    )

    if exists:
        return await message.answer(
            "❗ Bu kod band. Boshqa kod yuboring."
        )

    await state.update_data(code=code)
    await state.set_state(AddMovieState.title)

    await message.answer("🎬 Kino nomini yuboring.")


@router.message(AddMovieState.title, F.text)
async def add_title(message: Message, state: FSMContext):
    title = message.text.strip()

    if not title:
        return await message.answer(
            "Kino nomi bo‘sh bo‘lmasligi kerak."
        )

    await state.update_data(title=title)
    await state.set_state(AddMovieState.description)

    await message.answer("📝 Kino tavsifini yuboring.")


@router.message(AddMovieState.description, F.text)
async def add_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text.strip())

    await message.answer(
        "Kino turini tanlang:",
        reply_markup=visibility_keyboard("add_visibility")
    )


@router.callback_query(F.data.startswith("add_visibility:"))
async def add_visibility(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return await call.answer("Ruxsat yo‘q", show_alert=True)

    choice = call.data.split(":")[1]

    if choice == "cancel":
        await state.clear()
        await call.message.answer(
            "Yuklash bekor qilindi.",
            reply_markup=movies_menu()
        )
        return await call.answer()

    if choice not in ("all", "premium"):
        return await call.answer("Noto‘g‘ri tanlov.", show_alert=True)

    data = await state.get_data()

    try:
        await save_movie(data, 1 if choice == "premium" else 0)
    except Exception:
        return await call.answer(
            "Kino saqlanmadi. Kodni tekshiring.",
            show_alert=True
        )

    await state.clear()

    await call.message.answer(
        "✅ <b>Kino muvaffaqiyatli saqlandi!</b>\n\n"
        f"🎬 {data['title']}\n"
        f"🔢 Kod: {data['code']}\n"
        f"Holati: {movie_visibility(choice == 'premium')}",
        reply_markup=movies_menu()
    )

    await call.answer("Saqlandi!")


# =========================
# KO‘P KINO YUKLASH
# =========================

@router.message(
    BulkMovieState.video,
    F.text == "⏹ Yuklashni yakunlash"
)
async def finish_bulk(message: Message, state: FSMContext):
    data = await state.get_data()
    count = data.get("saved_count", 0)

    await state.clear()

    await message.answer(
        "✅ <b>Ko‘p kino yuklash yakunlandi!</b>\n\n"
        f"📦 Saqlangan kinolar: {count} ta",
        reply_markup=movies_menu()
    )


@router.message(BulkMovieState.video, F.video)
async def bulk_video(message: Message, state: FSMContext):
    await state.update_data(file_id=message.video.file_id)
    await state.set_state(BulkMovieState.code)

    await message.answer(
        "🔢 Ushbu kinoning raqamli kodini yuboring."
    )


@router.message(BulkMovieState.code, F.text)
async def bulk_code(message: Message, state: FSMContext):
    code = message.text.strip()

    if not code.isdigit():
        return await message.answer(
            "Kod faqat raqam bo‘lishi kerak."
        )

    exists = await fetchone(
        "SELECT id FROM movies WHERE code=?",
        (code,)
    )

    if exists:
        return await message.answer(
            "Bu kod band. Boshqa kod yuboring."
        )

    await state.update_data(code=code)
    await state.set_state(BulkMovieState.title)

    await message.answer("🎬 Kino nomini yuboring.")


@router.message(BulkMovieState.title, F.text)
async def bulk_title(message: Message, state: FSMContext):
    title = message.text.strip()

    if not title:
        return await message.answer("Kino nomini kiriting.")

    await state.update_data(title=title)
    await state.set_state(BulkMovieState.description)

    await message.answer("📝 Kino tavsifini yuboring.")


@router.message(BulkMovieState.description, F.text)
async def bulk_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text.strip())

    await message.answer(
        "Kino turini tanlang:",
        reply_markup=visibility_keyboard("bulk_visibility")
    )


@router.callback_query(F.data.startswith("bulk_visibility:"))
async def bulk_visibility(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return await call.answer("Ruxsat yo‘q", show_alert=True)

    choice = call.data.split(":")[1]

    if choice == "cancel":
        await state.clear()
        await call.message.answer(
            "Yuklash bekor qilindi.",
            reply_markup=movies_menu()
        )
        return await call.answer()

    if choice not in ("all", "premium"):
        return await call.answer("Noto‘g‘ri tanlov.", show_alert=True)

    data = await state.get_data()

    try:
        await save_movie(data, 1 if choice == "premium" else 0)
    except Exception:
        return await call.answer(
            "Kino saqlanmadi. Kodni tekshiring.",
            show_alert=True
        )

    count = data.get("saved_count", 0) + 1

    await state.update_data(saved_count=count)
    await state.set_state(BulkMovieState.video)

    await call.message.answer(
        f"✅ <b>{data['title']}</b> saqlandi!\n"
        f"📦 Jami saqlangan: {count} ta\n\n"
        "Keyingi kino videosini yuboring yoki yuklashni yakunlang.",
        reply_markup=bulk_keyboard()
    )

    await call.answer("Kino saqlandi!")


# =========================
# KINO TAHRIRLASH
# =========================

@router.message(EditMovieState.code, F.text)
async def edit_find_movie(message: Message, state: FSMContext):
    code = message.text.strip()

    movie = await fetchone(
        "SELECT * FROM movies WHERE code=?",
        (code,)
    )

    if not movie:
        return await message.answer(
            "❌ Bu kod bilan kino topilmadi."
        )

    await state.update_data(
        movie_id=movie["id"],
        code=code
    )
    await state.set_state(EditMovieState.field)

    await message.answer(
        f"🎬 <b>{movie['title']}</b>\n"
        f"🔢 Kod: {movie['code']}\n\n"
        "Qaysi ma’lumotni tahrirlaymiz?",
        reply_markup=edit_fields_keyboard()
    )


@router.callback_query(F.data.startswith("edit_field:"))
async def edit_choose_field(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return await call.answer("Ruxsat yo‘q", show_alert=True)

    field = call.data.split(":")[1]

    allowed = {
        "title": "kino nomini",
        "description": "kino tavsifini",
        "year": "kino yilini",
        "genre": "kino janrini",
        "language": "kino tilini",
        "quality": "kino sifatini",
        "category": "kino kategoriyasini"
    }

    if field not in allowed:
        return await call.answer(
            "Noto‘g‘ri maydon.",
            show_alert=True
        )

    await state.update_data(edit_field=field)
    await state.set_state(EditMovieState.value)

    await call.message.answer(
        f"Yangi {allowed[field]} yuboring.\n\n"
        "Yilni raqam bilan kiriting."
    )

    await call.answer()


@router.message(EditMovieState.value, F.text)
async def edit_save_value(message: Message, state: FSMContext):
    data = await state.get_data()
    field = data.get("edit_field")
    value = message.text.strip()

    if field == "title" and not value:
        return await message.answer(
            "Kino nomi bo‘sh bo‘lmasligi kerak."
        )

    if field == "year":
        if not value.isdigit():
            return await message.answer(
                "Yilni raqam bilan kiriting."
            )
        value = int(value)

    allowed_fields = {
        "title", "description", "year",
        "genre", "language", "quality", "category"
    }

    if field not in allowed_fields:
        return await message.answer(
            "Tahrirlash maydoni noto‘g‘ri."
        )

    await execute(
        f"UPDATE movies SET {field}=? WHERE id=?",
        (value, data["movie_id"])
    )

    await state.clear()

    await message.answer(
        "✅ Kino ma’lumoti yangilandi!",
        reply_markup=movies_menu()
    )


# =========================
# KINO O‘CHIRISH
# =========================

@router.message(DeleteMovieState.code, F.text)
async def delete_find_movie(message: Message, state: FSMContext):
    code = message.text.strip()

    movie = await fetchone(
        "SELECT * FROM movies WHERE code=?",
        (code,)
    )

    if not movie:
        return await message.answer(
            "❌ Bu kod bilan kino topilmadi."
        )

    await state.update_data(movie_id=movie["id"])

    markup = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Ha, o‘chirish",
                callback_data="delete_confirm:yes"
            ),
            InlineKeyboardButton(
                text="❌ Yo‘q",
                callback_data="delete_confirm:no"
            )
        ]
    ])

    await message.answer(
        f"🗑 <b>{movie['title']}</b>\n"
        f"Kod: {movie['code']}\n\n"
        "Haqiqatan ham ushbu kinoni o‘chirmoqchimisiz?",
        reply_markup=markup
    )


@router.callback_query(F.data.startswith("delete_confirm:"))
async def delete_confirm(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return await call.answer("Ruxsat yo‘q", show_alert=True)

    choice = call.data.split(":")[1]

    if choice == "no":
        await state.clear()
        await call.message.answer(
            "O‘chirish bekor qilindi.",
            reply_markup=movies_menu()
        )
        return await call.answer()

    if choice != "yes":
        return await call.answer("Noto‘g‘ri tanlov.", show_alert=True)

    data = await state.get_data()
    movie_id = data.get("movie_id")

    if movie_id:
        await execute(
            "DELETE FROM favorites WHERE movie_id=?",
            (movie_id,)
        )
        await execute(
            "DELETE FROM movies WHERE id=?",
            (movie_id,)
        )

    await state.clear()

    await call.message.answer(
        "✅ Kino o‘chirildi.",
        reply_markup=movies_menu()
    )

    await call.answer("O‘chirildi!")


# =========================
# KINO RO‘YXATI
# =========================

@router.callback_query(F.data.startswith("movie_list:"))
async def movie_list_page(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return await call.answer("Ruxsat yo‘q", show_alert=True)

    try:
        _, page, filter_type = call.data.split(":")
        page = int(page)
    except (ValueError, TypeError):
        return await call.answer("Noto‘g‘ri sahifa.", show_alert=True)

    if filter_type not in ("all", "premium", "public"):
        return await call.answer("Noto‘g‘ri filtr.", show_alert=True)

    await render_movie_list(call, page, filter_type)
    await call.answer()


@router.callback_query(F.data.startswith("movie_toggle:"))
async def movie_toggle(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return await call.answer("Ruxsat yo‘q", show_alert=True)

    try:
        _, movie_id, page, filter_type = call.data.split(":")
        movie_id = int(movie_id)
        page = int(page)
    except (ValueError, TypeError):
        return await call.answer("Noto‘g‘ri so‘rov.", show_alert=True)

    if filter_type not in ("premium", "public"):
        return await call.answer("Noto‘g‘ri filtr.", show_alert=True)

    movie = await fetchone(
        "SELECT is_premium FROM movies WHERE id=?",
        (movie_id,)
    )

    if not movie:
        return await call.answer(
            "Kino topilmadi.",
            show_alert=True
        )

    new_value = 0 if movie["is_premium"] else 1

    await execute(
        "UPDATE movies SET is_premium=? WHERE id=?",
        (new_value, movie_id)
    )

    await call.answer("Kino turi o‘zgartirildi!")

    await render_movie_list(call, page, filter_type)
