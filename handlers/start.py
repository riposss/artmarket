from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards.main_menu import main_menu
from database.db import add_user
from aiogram.fsm.context import FSMContext
router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):

    await state.clear()
    
    await add_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.full_name
    )

    await message.answer(
        f"🎨 Добро пожаловать в ArtMarket, "
        f"{message.from_user.first_name}!\n\n"

        "ArtMarket — пространство, где творчество "
        "встречается с возможностями.\n\n"

        "🖌 Находи художников\n"
        "💰 Получай заказы\n"
        "🖼 Делись своими работами\n"
        "🤝 Находи единомышленников\n\n"

        "Выбери нужный раздел в меню.",
        reply_markup=main_menu
    )