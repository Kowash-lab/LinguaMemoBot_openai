from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, \
    ReplyKeyboardRemove
from config import SUPPORTED_LANGUAGES, QUIZ_TOPICS, PERSONALITIES


# Общие кнопки
def generate_end_keyboard() -> InlineKeyboardMarkup:
    """Генерирует инлайн-клавиатуру с кнопкой 'Завершить'."""
    buttons = [
        [InlineKeyboardButton(text="Завершить ❌", callback_data="start")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_add_input_language_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора ЯЗЫКА ВВОДА для сценария 'Добавить слово'."""
    buttons = [
        [InlineKeyboardButton(text="Английский 🇬🇧", callback_data="add_lang_en")],
        [InlineKeyboardButton(text="Шведский 🇸🇪", callback_data="add_lang_sv")],
        [InlineKeyboardButton(text="Русский 🇷🇺", callback_data="add_lang_ru")],
        [InlineKeyboardButton(text="⬅️ Отмена", callback_data="add_word_cancel")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_cancel_keyboard(language: str) -> ReplyKeyboardMarkup:
    """Генерирует клавиатуру с кнопкой 'Отмена'."""
    buttons = [
        [KeyboardButton(text=f"Отмена_{language}")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, one_time_keyboard=True)


def generate_remove_keyboard() -> ReplyKeyboardRemove:
    """Удаляет клавиатуру."""
    return ReplyKeyboardRemove()


# Меню
def generate_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Генерирует главное меню бота."""
    buttons = [
        [InlineKeyboardButton(text="🧠 Словарный тренажер", callback_data="show_vocabulary_menu")],
        [
            InlineKeyboardButton(text="💬 Чат с AI", callback_data="show_gpt_menu"),
            InlineKeyboardButton(text="🎙 Голосовой чат", callback_data="start_voice_chat")
        ],
        [
            InlineKeyboardButton(text="🎲 Quiz", callback_data="show_quiz_menu"),
            InlineKeyboardButton(text="🖼️ Распознать фото", callback_data="start_image_recognition")
        ],
        [
            InlineKeyboardButton(text="🎭 Поговорить с личностью", callback_data="show_talk_menu"),
            InlineKeyboardButton(text="🔮 Случайный факт", callback_data="random_fact")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_quiz_options_keyboard(options: list) -> InlineKeyboardMarkup:
    """Клавиатура для ответов в квизе."""
    buttons = []
    for opt in options:
        buttons.append([InlineKeyboardButton(text=opt, callback_data=f"quiz_answer_{opt}")])
    buttons.append([InlineKeyboardButton(text="Завершить Quiz ❌", callback_data="start")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# Словарный тренажер
def generate_language_keyboard(languages: dict) -> InlineKeyboardMarkup:
    """Создает клавиатуру с кнопками для выбора языка."""
    buttons = []
    for lang_code, lang_info in languages.items():
        button = InlineKeyboardButton(
            text=f"{lang_info['name']} {lang_info['flag']}",
            callback_data=f"set_language_{lang_code}"
        )
        buttons.append([button])

    buttons.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="start")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_vocabulary_menu_keyboard(language: str) -> InlineKeyboardMarkup:
    """Клавиатура для меню словарного тренажера после выбора языка."""
    buttons = [
        [InlineKeyboardButton(text="📚 Тренировка (из словаря)", callback_data="train_from_json")],
        [InlineKeyboardButton(text="🧠 Тренировка (от GPT)", callback_data="train_from_gpt")],
        [InlineKeyboardButton(text="➕ Добавить слово", callback_data="add_word")],
        [InlineKeyboardButton(text="⬅️ Сменить язык", callback_data="change_language")],
        [InlineKeyboardButton(text="❌ Завершить тренировку", callback_data="start")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_answer_language_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора языка ответа: Английский, Шведский, Русский."""
    buttons = [
        [InlineKeyboardButton(text="Английский 🇬🇧", callback_data="set_answer_lang_en")],
        [InlineKeyboardButton(text="Шведский 🇸🇪", callback_data="set_answer_lang_sv")],
        [InlineKeyboardButton(text="Русский 🇷🇺", callback_data="set_answer_lang_ru")],
        [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="start")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_russian_pair_keyboard() -> InlineKeyboardMarkup:
    """Если выбран русский как язык ответа, выберите пару: ru-en или ru-sv."""
    buttons = [
        [InlineKeyboardButton(text="Русский ↔ Английский 🇷🇺-🇬🇧", callback_data="set_pair_ru-en")],
        [InlineKeyboardButton(text="Русский ↔ Шведский 🇷🇺-🇸🇪", callback_data="set_pair_ru-sv")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="show_vocabulary_menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_training_feedback_keyboard(mode: str, language: str) -> InlineKeyboardMarkup:
    """Клавиатура после ответа в тренажере."""
    buttons = [
        [InlineKeyboardButton(text="Продолжить 👉", callback_data=f"continue_{mode}")],
        [InlineKeyboardButton(text="⬅️ В меню тренажера", callback_data=f"show_vocabulary_menu_from_training_{language}")],
        [InlineKeyboardButton(text="Завершить ❌", callback_data="start")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_add_word_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для подтверждения добавления слова."""
    buttons = [
        [InlineKeyboardButton(text="✅ Добавить", callback_data="confirm_add_word")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="add_word_cancel")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# Quiz
def generate_quiz_feedback_keyboard(topic: str) -> InlineKeyboardMarkup:
    """Клавиатура после ответа в квизе."""
    buttons = [
        [InlineKeyboardButton(text="Продолжить", callback_data=f"quiz_continue_{topic}")],
        [InlineKeyboardButton(text="Завершить ❌", callback_data="start")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# Прочие
def generate_talk_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора личности."""
    buttons = []
    for key in PERSONALITIES.keys():
        buttons.append([InlineKeyboardButton(text=key.replace('_', ' ').title(), callback_data=f"talk_start_{key}")])
    buttons.append([InlineKeyboardButton(text="Завершить ❌", callback_data="start")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_quiz_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора темы Quiz."""
    buttons = []
    for key, name in QUIZ_TOPICS.items():
        buttons.append([InlineKeyboardButton(text=f"Тема: {name.capitalize()}", callback_data=f"quiz_start_{key}")])
    buttons.append([InlineKeyboardButton(text="Завершить Quiz ❌", callback_data="start")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def generate_random_fact_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для получения нового факта."""
    buttons = [
        [InlineKeyboardButton(text="Еще один факт", callback_data="random_fact")],
        [InlineKeyboardButton(text="Завершить ❌", callback_data="start")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)