from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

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