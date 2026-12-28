
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup,
    InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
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
