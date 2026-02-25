from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def role_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Учитель", callback_data="role:teacher"
                ),
                InlineKeyboardButton(
                    text="Ученик", callback_data="role:student"
                ),
            ]
        ]
    )


def add_student_role_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Стать также учеником", callback_data="role:both"
                ),
            ]
        ]
    )
