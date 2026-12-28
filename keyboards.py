
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)


def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🔎 Kino qidirish"),
                KeyboardButton(text="📂 Kategoriyalar")
            ],
            [
                KeyboardButton(text="🆕 Yangi kinolar"),
                KeyboardButton(text="🔥 Mashhur kinolar")
            ],
            [
                KeyboardButton(text="❤️ Sevimlilar"),
                KeyboardButton(text="👑 Premium")
            ],
            [
                KeyboardButton(text="📩 Kino so‘rash"),
                KeyboardButton(text="👤 Profil")
            ]
        ],
        resize_keyboard=True
    )


def admin_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🎬 Kinolar"),
                KeyboardButton(text="📊 Statistika")
            ],
            [
                KeyboardButton(text="🔐 Kanallar"),
                KeyboardButton(text="📨 Xabar yuborish")
            ],
            [
                KeyboardButton(text="👥 Foydalanuvchilar"),
                KeyboardButton(text="📥 Zayavkalar")
            ],
            [
                KeyboardButton(text="🎨 Dizayn"),
                KeyboardButton(text="⚙️ Sozlamalar")
            ],
            [
                KeyboardButton(text="✉️ Kino so‘rovlari"),
                KeyboardButton(text="⏪ Orqaga")
            ]
        ],
        resize_keyboard=True
    )


def movies_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📥 Kino yuklash"),
                KeyboardButton(text="📦 Ko‘p kino yuklash")
            ],
            [
                KeyboardButton(text="📝 Kino tahrirlash"),
                KeyboardButton(text="🗑 Kino o‘chirish")
            ],
            [
                KeyboardButton(text="📋 Kinolar ro‘yxati")
            ],
            [
                KeyboardButton(text="👑 Premium kinolar"),
                KeyboardButton(text="🌍 Ommaviy kinolar")
            ],
            [
                KeyboardButton(text="🎨 Kino uslubi")
            ],
            [
                KeyboardButton(text="⬅️ Orqaga")
            ]
        ],
        resize_keyboard=True
    )


def cancel_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Bekor qilish")]
        ],
        resize_keyboard=True
    )


def movie_actions(code):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="❤️ Sevimlilarga qo‘shish / o‘chirish",
                callback_data=f"fav:{code}"
            )
        ]
    ])
