from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from constants.privacy import PRIVACY_TEXT

from config import SUPPORT_USERNAME

from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from constants.rules import (
    RULES_TEXT,
    RULES_VERSION
)

from keyboards.rules import rules_menu
from keyboards.main_menu import main_menu

from database.db import (
    add_user,
    accept_rules,
    has_accepted_rules
)


router = Router()


@router.message(Command("rules"))
@router.message(F.text == "📜 Правила")
async def show_rules(message: Message):

    accepted = await has_accepted_rules(
        message.from_user.id,
        RULES_VERSION
    )

    await message.answer(
        RULES_TEXT,
        reply_markup=None if accepted else rules_menu
    )


@router.callback_query(
    F.data.startswith("accept_rules:")
)
async def confirm_rules(
    callback: CallbackQuery,
    state: FSMContext
):

    version = int(callback.data.split(":")[1])

    if version != RULES_VERSION:

        await callback.answer(
            "Правила обновились. Откройте /rules.",
            show_alert=True
        )
        return

    await add_user(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.full_name
    )

    await accept_rules(
        callback.from_user.id,
        RULES_VERSION
    )

    await state.clear()
    await callback.answer()

    await callback.message.edit_text(
        "✅ Вы приняли правила ArtMarket."
    )

    await callback.message.answer(
        "🎨 Добро пожаловать в ArtMarket!\n\n"
        "Выберите нужный раздел.",
        reply_markup=main_menu
    )


@router.callback_query(F.data == "decline_rules")
async def decline_rules(callback: CallbackQuery):

    await callback.answer()

    await callback.message.answer(
        "Для использования ArtMarket "
        "необходимо принять правила.\n\n"
        "Открыть правила: /rules"
    )

@router.message(Command("privacy"))
async def show_privacy(message: Message):

    await message.answer(
        PRIVACY_TEXT
    )


@router.message(Command("support"))
async def show_support(message: Message):

    if not SUPPORT_USERNAME:

        await message.answer(
            "Поддержка временно недоступна."
        )

        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💬 Написать в поддержку",
                    url=f"https://t.me/{SUPPORT_USERNAME}"
                )
            ]
        ]
    )

    await message.answer(

        "🛡 Поддержка ArtMarket\n\n"

        "Вы можете обратиться к нам, если:\n\n"

        "• Возникла проблема со сделкой.\n"
        "• Вы обнаружили ошибку в работе бота.\n"
        "• Нарушены ваши авторские права.\n"
        "• Вы хотите обжаловать блокировку.\n"
        "• У вас есть вопросы о персональных данных.\n"
        "• Вы хотите предложить улучшение.\n\n"

        "При обращении по сделке укажите "
        "её номер и опишите ситуацию.",

        reply_markup=keyboard
    )

@router.callback_query(
    F.data == "show_privacy"
)
async def privacy_callback(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.answer(
        PRIVACY_TEXT
    )