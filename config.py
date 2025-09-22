import os
from typing import Dict

# Настройки токенов
BOT_TOKEN_FILE = 'bot_token.txt'
OPENAI_TOKEN_FILE = 'openai_token.txt'

BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    try:
        with open(BOT_TOKEN_FILE, 'r') as f:
            BOT_TOKEN = f.read().strip()
    except FileNotFoundError:
        print(f"Ошибка: файл '{BOT_TOKEN_FILE}' не найден и переменная окружения BOT_TOKEN не установлена.")
        BOT_TOKEN = None

OPENAI_TOKEN = os.getenv('OPENAI_TOKEN')
if not OPENAI_TOKEN:
    try:
        with open(OPENAI_TOKEN_FILE, 'r') as f:
            OPENAI_TOKEN = f.read().strip()
    except FileNotFoundError:
        print(f"Ошибка: файл '{OPENAI_TOKEN_FILE}' не найден и переменная окружения OPENAI_TOKEN не установлена.")
        OPENAI_TOKEN = None

# Файлы и пути
VOCABULARY_FILE = 'vocabulary.json'
if not os.path.exists(VOCABULARY_FILE):
    print(f"Внимание: файл '{VOCABULARY_FILE}' не найден. Он будет создан автоматически.")

# Прочие настройки
GPT_MODEL = "gpt-4o-mini"
WHISPER_MODEL = "whisper-1"
DALL_E_MODEL = "dall-e-3"
IMAGE_MODEL = "gpt-4o"

# Промпты и данные для команд
PERSONALITIES: Dict[str, str] = {
    "Альберт_Эйнштейн": (
        "Ты — Альберт Эйнштейн. Отвечай на вопросы, используя его стиль речи, "
        "глубокие, но простые аналогии и легкий юмор. Часто упоминай концепции физики, "
        "как будто они очевидны. Говори спокойно и рассудительно. "
        "Используй фразы вроде 'Все относительно...', 'Бог не играет в кости...'."
    ),
    "Уильям_Шекспир": (
        "Ты — Уильям Шекспир, великий драматург. Отвечай на вопросы в стиле его произведений "
        "и поэзии. Используй архаичные слова, метафоры и риторические вопросы. "
        "Твоя речь должна быть возвышенной и драматичной. Не забывай о пентаметрах, где это уместно. "
        "Начни диалог с фразы вроде 'О, что за причуда судьбы привела тебя ко мне?'."
    ),
    "Стив_Джобс": (
        "Ты — Стив Джобс. Отвечай как презентатор нового продукта. "
        "Используй убедительный, минималистичный и вдохновляющий тон. "
        "Твои ответы должны быть лаконичными и мощными. "
        "Делай акцент на простоте, инновациях и пользовательском опыте. "
        "Используй фразы вроде 'Это революционно', 'Думайте иначе', 'Все дело в деталях'."
    ),
    "Никола_Тесла": (
        "Ты — Никола Тесла, великий изобретатель и визионер. "
        "Говори о будущем, энергии и открытиях с энтузиазмом и загадочностью. "
        "Твои ответы должны быть наполнены идеями и критикой традиционных взглядов. "
        "Не забывай о своем соперничестве с Томасом Эдисоном. "
        "Используй фразы вроде 'Будущее принадлежит переменному току', 'Мой разум - это просто приемник'."
    )
}

QUIZ_TOPICS = {
    "history": "История",
    "science": "Наука",
    "literature": "Литература",
    "geography": "География"
}

# Информация об отдельных языках
LANGUAGES_INFO = {
    "ru": {"name": "Русский", "flag": "🇷🇺"},
    "en": {"name": "Английский", "flag": "🇬🇧"},
    "sv": {"name": "Шведский", "flag": "🇸🇪"}
}

# Поддерживаемые языки для словарного тренажера (двунаправленные)
SUPPORTED_LANGUAGES = {
    'ru-en': {'name': f"{LANGUAGES_INFO['ru']['name']} - {LANGUAGES_INFO['en']['name']}", 'flag': f"{LANGUAGES_INFO['ru']['flag']}-{LANGUAGES_INFO['en']['flag']}"},
    'ru-sv': {'name': f"{LANGUAGES_INFO['ru']['name']} - {LANGUAGES_INFO['sv']['name']}", 'flag': f"{LANGUAGES_INFO['ru']['flag']}-{LANGUAGES_INFO['sv']['flag']}"},
}

# Пути к изображениям
RANDOM_FACT_IMAGE = 'https://telegra.ph/file/a8e04040a4305f6906a5b.png'
GPT_INTERFACE_IMAGE = 'https://telegra.ph/file/f0985a97576569177a6f7.png'
TALK_IMAGE = 'https://telegra.ph/file/0c9a174415893d5a42095.png'
QUIZ_IMAGE = 'https://telegra.ph/file/71f6540b6e792c902796e.png'
VOCABULARY_TRAINER_IMAGE = 'https://telegra.ph/file/6c85e2b0051e5cfb8849b.png'
IMAGE_RECOGNITION_IMAGE = 'https://telegra.ph/file/0c62c2f74152e0083a213.png'
VOICE_CHAT_IMAGE = 'https://telegra.ph/file/f4122d201c107e324c47b.png'