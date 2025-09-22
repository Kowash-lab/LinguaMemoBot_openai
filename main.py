import os
import json
import logging
import random
import asyncio
import aiohttp

from typing import Dict, Any

from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
from aiogram.client.default import DefaultBotProperties

# Импорт необходимых модулей из ваших файлов
from openai_client import OpenAIAPIClient
from keyboards import (
    generate_main_menu_keyboard, generate_end_keyboard, generate_talk_menu_keyboard,
    generate_quiz_menu_keyboard, generate_vocabulary_menu_keyboard,
    generate_language_keyboard, generate_quiz_feedback_keyboard,
    generate_cancel_keyboard, generate_remove_keyboard, generate_random_fact_keyboard,
    generate_quiz_options_keyboard, generate_training_feedback_keyboard,
    generate_add_word_confirmation_keyboard, generate_answer_language_keyboard,
    generate_russian_pair_keyboard
)
from keyboards import generate_add_input_language_keyboard
from config import (
    BOT_TOKEN, OPENAI_TOKEN, VOCABULARY_FILE, SUPPORTED_LANGUAGES, LANGUAGES_INFO,
    PERSONALITIES, QUIZ_TOPICS, RANDOM_FACT_IMAGE, GPT_INTERFACE_IMAGE,
    TALK_IMAGE, QUIZ_IMAGE, VOCABULARY_TRAINER_IMAGE, IMAGE_RECOGNITION_IMAGE,
    VOICE_CHAT_IMAGE, GPT_MODEL, WHISPER_MODEL, DALL_E_MODEL, IMAGE_MODEL
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
dp = Dispatcher(storage=MemoryStorage())
openai_client = OpenAIAPIClient(api_key=OPENAI_TOKEN)


# Определение состояний для FSM
class UserStates(StatesGroup):
    MAIN_MENU = State()
    GPT_INTERFACE = State()
    TALK_MODE = State()
    QUIZ_MODE = State()
    QUIZ_ANSWER = State()
    VOCABULARY_TRAINER = State()
    FACT_MODE = State()
    QUIZ_SELECT_TOPIC = State()
    VOCABULARY_SELECT_DIRECTION = State()
    TRAINING_JSON_QUESTION = State()
    TRAINING_GPT_QUESTION = State()
    ADD_WORD_ORIGINAL = State()
    ADD_WORD_CONFIRM = State()
    IMAGE_RECOGNITION = State()
    VOICE_CHAT = State()


# Вспомогательные функции для словаря

def load_vocabulary():
    try:
        with open(VOCABULARY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            merged_data = SUPPORTED_LANGUAGES.copy()
            for lang, content in data.items():
                if lang in merged_data:
                    merged_data[lang] = content
                else:
                    merged_data[lang] = content
            return merged_data
    except (FileNotFoundError, json.JSONDecodeError):
        logging.info("Файл словаря не найден или поврежден. Создаю новый.")
        new_vocab = SUPPORTED_LANGUAGES.copy()
        for lang_code in new_vocab:
            new_vocab[lang_code]['data'] = {'verb': []}
        return new_vocab


def save_vocabulary(data):
    try:
        with open(VOCABULARY_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logging.error(f"Ошибка при сохранении словаря: {e}")


vocabulary = load_vocabulary()


# ОБРАБОТЧИКИ КОМАНД И НАВИГАЦИИ

@dp.message(Command("start"))
async def handle_start_command(message: types.Message, state: FSMContext):
    logging.info(f"User {message.from_user.id} started the bot.")
    await state.clear()
    await state.set_state(UserStates.MAIN_MENU)
    await message.answer(
        "👋 Привет! Я твой интерактивный помощник LinguaMemoBot. Выбери опцию ниже:",
        reply_markup=generate_main_menu_keyboard()
    )


@dp.callback_query(F.data == "toggle_direction", UserStates.VOCABULARY_TRAINER)
async def handle_toggle_direction(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    data_key = user_data.get('language_data_key')
    if not data_key or '-' not in data_key:
        await callback_query.message.answer("Сначала выберите язык тренировки.")
        return
    source_lang, target_lang = data_key.split('-')
    current_dir = user_data.get('direction_lang', source_lang)
    # Переключение направления
    new_dir = target_lang if current_dir == source_lang else source_lang
    await state.update_data(direction_lang=new_dir)
    await state.set_state(UserStates.VOCABULARY_TRAINER)
    dir_text = f"{LANGUAGES_INFO[new_dir]['name']} → {LANGUAGES_INFO[target_lang]['name']}" if new_dir == source_lang else f"{LANGUAGES_INFO[target_lang]['name']} → {LANGUAGES_INFO[source_lang]['name']}"
    await callback_query.message.edit_text(
        f"Направление изменено: {dir_text}\n\nВыберите режим тренировки:",
        reply_markup=generate_vocabulary_menu_keyboard(data_key)
    )

@dp.callback_query(F.data == "start_voice_chat")
async def handle_start_voice_chat(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.set_state(UserStates.VOICE_CHAT)
    await callback_query.message.answer(
        "🎙 Голосовой чат\n\nОтправь голосовое сообщение (voice). Я его распознаю и отвечу.",
        reply_markup=generate_end_keyboard()
    )

@dp.message(F.voice, UserStates.VOICE_CHAT)
async def handle_voice_message(message: types.Message, state: FSMContext):
    await message.bot.send_chat_action(message.chat.id, "typing")
    try:
        file = await bot.get_file(message.voice.file_id)
        file_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file.file_path}"
        async with aiohttp.ClientSession() as session:
            async with session.get(file_url) as resp:
                resp.raise_for_status()
                audio_bytes = await resp.read()
        text = await openai_client.transcribe_audio(audio_bytes)
        if not text:
            await message.answer("Не удалось распознать речь. Попробуйте ещё раз.", reply_markup=generate_end_keyboard())
            return
        reply = await openai_client.get_chat_response([{"role": "user", "content": text}])
        await message.answer(f"🗣️ Ты сказал: {text}\n\n🤖 Ответ: {reply}", reply_markup=generate_end_keyboard())
    except Exception as e:
        logging.error(f"Ошибка обработки голосового сообщения: {e}")
        await message.answer("Произошла ошибка при обработке голосового сообщения.", reply_markup=generate_end_keyboard())


@dp.message(UserStates.VOICE_CHAT)
async def handle_voice_chat_other(message: types.Message, state: FSMContext):
    # Игнорировать неголосовые сообщения в состоянии голосового чата
    await message.answer("Пожалуйста, отправьте голосовое сообщение (иконка микрофона).",
                         reply_markup=generate_end_keyboard())


@dp.callback_query(F.data == "start_image_recognition")
async def handle_start_image_recognition(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    # Restore explicit state to match older working flow
    await state.set_state(UserStates.IMAGE_RECOGNITION)
    await callback_query.message.answer(
        "🖼 Распознавание изображений\n\nОтправь фотографию — я опишу, что на ней.",
        reply_markup=generate_end_keyboard()
    )


@dp.callback_query(F.data == "start")
async def handle_start_callback(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.clear()
    await state.set_state(UserStates.MAIN_MENU)
    await callback_query.message.answer(
        "👋 Привет! Я твой интерактивный помощник LinguaMemoBot. Выбери опцию ниже:",
        reply_markup=generate_main_menu_keyboard()
    )


@dp.message(F.document)
async def handle_image_document(message: types.Message, state: FSMContext):
    try:
        doc = message.document
        mime = (doc.mime_type or '').lower()
        if not mime.startswith('image/'):
            return  # Игнорировать документы, не являющиеся изображениями
        await message.bot.send_chat_action(message.chat.id, "typing")
        file = await bot.get_file(doc.file_id)
        file_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file.file_path}"
        async with aiohttp.ClientSession() as session:
            async with session.get(file_url) as resp:
                resp.raise_for_status()
                image_bytes = await resp.read()
        description = await openai_client.describe_image_bytes(image_bytes, mime=mime)
        await message.answer(f"🖼 Описание изображения\n\n{description}", reply_markup=generate_end_keyboard())
    except Exception as e:
        logging.error(f"Ошибка при обработке изображения-документа: {e}")
        await message.answer("Не удалось обработать изображение. Попробуйте ещё раз.", reply_markup=generate_end_keyboard())


# Обработчики для состояния IMAGE_RECOGNITION
@dp.message(F.photo, UserStates.IMAGE_RECOGNITION)
async def handle_photo_message_in_state(message: types.Message, state: FSMContext):
    await message.bot.send_chat_action(message.chat.id, "typing")
    try:
        photo = message.photo[-1]
        file = await bot.get_file(photo.file_id)
        file_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file.file_path}"
        async with aiohttp.ClientSession() as session:
            async with session.get(file_url) as resp:
                resp.raise_for_status()
                image_bytes = await resp.read()

        ext = (file.file_path or '').split('.')[-1].lower()
        mime = 'image/jpeg'
        if ext in ('png',):
            mime = 'image/png'
        elif ext in ('webp',):
            mime = 'image/webp'
        description = await openai_client.describe_image_bytes(image_bytes, mime=mime)
        await message.answer(f"🖼 Описание изображения\n\n{description}", reply_markup=generate_end_keyboard())
    except Exception as e:
        logging.error(f"Ошибка при обработке изображения (state): {e}")
        await message.answer("Не удалось обработать изображение. Попробуйте ещё раз.", reply_markup=generate_end_keyboard())


@dp.message(F.document, UserStates.IMAGE_RECOGNITION)
async def handle_image_document_in_state(message: types.Message, state: FSMContext):
    try:
        doc = message.document
        mime = (doc.mime_type or '').lower()
        if not mime.startswith('image/'):
            await message.answer("Пожалуйста, отправьте изображение (фото или файл).", reply_markup=generate_end_keyboard())
            return
        await message.bot.send_chat_action(message.chat.id, "typing")
        file = await bot.get_file(doc.file_id)
        file_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file.file_path}"
        async with aiohttp.ClientSession() as session:
            async with session.get(file_url) as resp:
                resp.raise_for_status()
                image_bytes = await resp.read()
        description = await openai_client.describe_image_bytes(image_bytes, mime=mime)
        await message.answer(f"🖼 Описание изображения\n\n{description}", reply_markup=generate_end_keyboard())
    except Exception as e:
        logging.error(f"Ошибка при обработке изображения-документа (state): {e}")
        await message.answer("Не удалось обработать изображение. Попробуйте ещё раз.", reply_markup=generate_end_keyboard())


@dp.message(UserStates.IMAGE_RECOGNITION)
async def handle_image_recognition_other(message: types.Message, state: FSMContext):
    await message.answer("Пожалуйста, отправьте фотографию (как фото или файл-изображение).", reply_markup=generate_end_keyboard())


@dp.callback_query(F.data == "show_gpt_menu", UserStates.MAIN_MENU)
async def handle_show_gpt_menu(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.set_state(UserStates.GPT_INTERFACE)
    await callback_query.message.answer(
        "💬 **Чат с AI**\n\nЗадавай любой вопрос! Я готов к чату.",
        reply_markup=generate_end_keyboard()
    )


@dp.callback_query(F.data == "show_talk_menu", UserStates.MAIN_MENU)
async def handle_show_talk_menu(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.set_state(UserStates.TALK_MODE)
    await callback_query.message.answer(
        "🎭 **Поговорить с личностью**\n\nВыбери личность, чтобы начать разговор:",
        reply_markup=generate_talk_menu_keyboard()
    )


@dp.callback_query(F.data == "show_quiz_menu", UserStates.MAIN_MENU)
async def handle_show_quiz_menu(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.set_state(UserStates.QUIZ_SELECT_TOPIC)
    await state.update_data(quiz_score=0)
    await callback_query.message.answer(
        "🎲 **Quiz**\n\nВыбери тему, чтобы проверить свои знания:",
        reply_markup=generate_quiz_menu_keyboard()
    )


@dp.callback_query(F.data == "show_vocabulary_menu")
async def handle_show_vocabulary_menu(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.set_state(UserStates.VOCABULARY_TRAINER)
    await state.update_data(language_data_key=None, direction_lang=None)
    await callback_query.message.answer(
        "🧠 **Словарный тренажер**\n\nСначала выбери язык, НА КОТОРОМ будешь ОТВЕЧАТЬ:",
        reply_markup=generate_answer_language_keyboard()
    )


@dp.callback_query(F.data == "change_language", UserStates.VOCABULARY_TRAINER)
async def handle_change_language(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.update_data(language_data_key=None, direction_lang=None)
    await callback_query.message.answer(
        "Выбери язык, на котором будешь отвечать:",
        reply_markup=generate_answer_language_keyboard()
    )


# Логика выбора языка ответа
@dp.callback_query(F.data.in_({"set_answer_lang_en", "set_answer_lang_sv", "set_answer_lang_ru"}), UserStates.VOCABULARY_TRAINER)
async def handle_set_answer_language(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    # Если мы находимся в сценарии добавления слова, этот обработчик должен быть пропущен
    data = await state.get_data()
    if data.get('pending_add_word'):
        return
    code = callback_query.data.split('_')[-1]  # en | sv | ru
    if code == 'en':
        await state.update_data(language_data_key='ru-en', direction_lang='en')
        await callback_query.message.edit_text(
            f"Вы выбрали отвечать на Английском. Теперь выберите режим тренировки:",
            reply_markup=generate_vocabulary_menu_keyboard('ru-en')
        )
    elif code == 'sv':
        await state.update_data(language_data_key='ru-sv', direction_lang='sv')
        await callback_query.message.edit_text(
            f"Вы выбрали отвечать на Шведском. Теперь выберите режим тренировки:",
            reply_markup=generate_vocabulary_menu_keyboard('ru-sv')
        )
    else:  # ru
        await state.update_data(direction_lang='ru')
        await callback_query.message.edit_text(
            "Выберите языковую пару для тренировки:",
            reply_markup=generate_russian_pair_keyboard()
        )


@dp.callback_query(F.data.startswith("set_pair_"), UserStates.VOCABULARY_TRAINER)
async def handle_set_pair_for_russian(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    # Extract pair after the prefix 'set_pair_'
    pair = callback_query.data[len("set_pair_"):]  # expected: 'ru-en' | 'ru-sv'
    if pair not in SUPPORTED_LANGUAGES:
        await callback_query.message.answer("Эта пара не поддерживается.")
        return
    await state.update_data(language_data_key=pair, direction_lang='ru')
    await callback_query.message.edit_text(
        f"Вы выбрали пару {SUPPORTED_LANGUAGES[pair]['name']}. Теперь выберите режим тренировки:",
        reply_markup=generate_vocabulary_menu_keyboard(pair)
    )


@dp.callback_query(F.data.startswith("set_language_"), UserStates.VOCABULARY_TRAINER)
async def handle_set_language(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    lang_code = callback_query.data.split('_', 2)[-1]
    if lang_code not in SUPPORTED_LANGUAGES:
        await callback_query.message.answer("Извините, этот язык не поддерживается.")
        return
    direction_lang = lang_code.split('-')[0]
    await state.update_data(language_data_key=lang_code, direction_lang=direction_lang, correct_answers=0)
    await state.set_state(UserStates.VOCABULARY_TRAINER)
    await callback_query.message.edit_text(
        f"Вы выбрали {SUPPORTED_LANGUAGES[lang_code]['name']}. Теперь выберите режим тренировки:",
        reply_markup=generate_vocabulary_menu_keyboard(lang_code)
    )


# ОБРАБОТЧИК ДЛЯ "СЛУЧАЙНОГО ФАКТА"
@dp.callback_query(F.data == "random_fact")
async def handle_random_fact(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.set_state(UserStates.FACT_MODE)
    user_data = await state.get_data()
    facts = user_data.get('facts')
    current_fact_index = user_data.get('current_fact_index', 0)
    if not facts or current_fact_index >= len(facts):
        prompt = (
            "Расскажи 10 случайных, интересных и коротких фактов в веселой манере. "
            "Каждый факт должен начинаться с фразы 'А ты знал, что...' "
            "Отформатируй ответ в виде JSON объекта с полем 'facts', содержащим массив строк."
        )
        try:
            wait_message = await callback_query.message.answer("🔮 Генерирую новые факты, подождите...")
            response_json = await openai_client.get_chat_response([{"role": "user", "content": prompt}])
            json_string = response_json[response_json.find('{'):response_json.rfind('}') + 1]
            facts_data = json.loads(json_string)
            facts = facts_data.get('facts', [])
            current_fact_index = 0
            await state.update_data(facts=facts, current_fact_index=current_fact_index)
            await wait_message.delete()
        except (json.JSONDecodeError, ValueError) as e:
            logging.error(f"Не удалось разобрать данные фактов: {e}")
            await callback_query.message.answer("Не удалось сгенерировать факты. Попробуйте еще раз.",
                                                reply_markup=generate_random_fact_keyboard())
            return
    if facts:
        await callback_query.message.answer(
            f"🔮 **Случайный факт**\n\n{facts[current_fact_index]}",
            reply_markup=generate_random_fact_keyboard()
        )
        await state.update_data(current_fact_index=current_fact_index + 1)
    else:
        await callback_query.message.answer("Не удалось сгенерировать факты. Попробуйте еще раз.",
                                            reply_markup=generate_random_fact_keyboard())


# ОБНОВЛЕННЫЕ ОБРАБОТЧИКИ ДЛЯ QUIZ
@dp.callback_query(F.data.startswith("quiz_start_"), UserStates.QUIZ_SELECT_TOPIC)
async def handle_quiz_start(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    topic_key = callback_query.data.split('_')[-1]
    await state.update_data(quiz_topic=topic_key, quiz_score=0)
    prompt = (
        f"Создай 15 вопросов для викторины по теме {QUIZ_TOPICS[topic_key]}. "
        "Формат строго JSON с ключом 'questions' — массив объектов: {question, correct_answer, options}. "
        "'options' должен содержать ровно 4 текста с включением правильного ответа."
    )
    try:
        wait_message = await callback_query.message.answer("🎲 Генерирую вопросы, подождите...")
        response_json = await openai_client.get_chat_response([{"role": "user", "content": prompt}])
        json_string = response_json[response_json.find('{'):response_json.rfind('}') + 1]
        data = json.loads(json_string)
        raw = data.get('questions', []) if isinstance(data, dict) else []
        pool = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            q = item.get('question')
            ca = item.get('correct_answer')
            opts = item.get('options') if isinstance(item.get('options'), list) else []
            #  Убедитесь, что указан правильный ответ и ровно 4 варианта.
            if ca and ca not in opts:
                opts.append(ca)
            opts = [str(o) for o in opts]
            while len(opts) < 4 and ca:
                synth = f"{ca}_вариант{len(opts)+1}"
                if synth not in opts:
                    opts.append(synth)
            opts = opts[:4]
            if q and ca and len(opts) == 4:
                random.shuffle(opts)
                pool.append({"question": str(q), "correct_answer": str(ca), "options": opts})
        # Проверить пул
        if not pool:
            raise ValueError("Пустой пул вопросов")
        random.shuffle(pool)
        await state.update_data(quiz_pool=pool, quiz_pos=0)
        await wait_message.delete()
        # Present first
        await present_quiz_question(callback_query, state)
    except Exception as e:
        logging.error(f"Не удалось сгенерировать вопросы Quiz-a: {e}")
        await callback_query.message.answer("Не удалось сгенерировать вопросы. Попробуйте еще раз.", reply_markup=generate_quiz_menu_keyboard())


@dp.callback_query(F.data.startswith("quiz_continue_"))
async def handle_quiz_continue(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    pool = user_data.get('quiz_pool') or []
    pos = int(user_data.get('quiz_pos') or 0)
    # Advance position
    pos += 1
    if pos >= len(pool):
        # regenerate new batch for the same topic
        topic_key = user_data.get('quiz_topic')
        if topic_key:
            # Reuse start to generate a new pool
            await state.update_data(quiz_score=user_data.get('quiz_score', 0))
            await handle_quiz_start(callback_query, state)
            return
        else:
            await callback_query.message.answer("Сессия викторины потеряна. Начните заново.", reply_markup=generate_quiz_menu_keyboard())
            return
    else:
        await state.update_data(quiz_pos=pos)
        await present_quiz_question(callback_query, state)


async def present_quiz_question(callback_query: types.CallbackQuery, state: FSMContext):
    user_data = await state.get_data()
    pool = user_data.get('quiz_pool') or []
    pos = int(user_data.get('quiz_pos') or 0)
    if not pool or pos >= len(pool):
        await callback_query.message.answer("Список вопросов пуст. Попробуйте начать Quiz заново.", reply_markup=generate_quiz_menu_keyboard())
        return
    item = pool[pos]
    question = item.get('question')
    correct = item.get('correct_answer')
    options = item.get('options') or []
    if correct and correct not in options:
        options.append(correct)
    while len(options) < 4 and correct:
        filler = f"{correct}_вариант{len(options)+1}"
        if filler not in options:
            options.append(filler)
    options = [str(o) for o in options][:4]
    random.shuffle(options)
    await state.update_data(correct_answer=correct)
    await state.set_state(UserStates.QUIZ_ANSWER)
    score = user_data.get('quiz_score', 0)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=o, callback_data=f"quiz_answer_{o}")] for o in options])
    topic_key = user_data.get('quiz_topic')
    await callback_query.message.answer(
        f"**Quiz: {QUIZ_TOPICS[topic_key].title()}**\n\nСчет: **{score}**\n\nВопрос: {question}",
        reply_markup=keyboard
    )


@dp.callback_query(F.data.startswith("quiz_answer_"), UserStates.QUIZ_ANSWER)
async def handle_quiz_answer(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_answer = callback_query.data.split('_', 2)[-1]
    user_data = await state.get_data()
    correct_answer = user_data.get('correct_answer')
    quiz_topic = user_data.get('quiz_topic')
    quiz_score = user_data.get('quiz_score', 0)

    if not correct_answer:
        quiz_questions = user_data.get('quiz_questions', {})
        current_question_index = user_data.get('current_question_index', 0)
        idx = max(0, current_question_index - 1)
        try:
            if quiz_topic and quiz_questions.get(quiz_topic):
                qa = quiz_questions[quiz_topic][idx]
                correct_answer = qa.get('correct_answer')
        except Exception as e:
            logging.error(f"Не удалось восстановить correct_answer: {e}")
        if not correct_answer:
            logging.error("correct_answer is missing in FSM data during quiz answer handling")
            await callback_query.message.answer(
                "Извините, кажется, мы потеряли текущий вопрос. Пожалуйста, начните викторину заново.",
                reply_markup=generate_quiz_menu_keyboard()
            )
            await state.set_state(UserStates.QUIZ_SELECT_TOPIC)
            return
    result_text = ""
    if user_answer.strip().lower() == correct_answer.strip().lower():
        quiz_score += 1
        result_text = f"✅ Верно! Ответ действительно **{correct_answer}**."
    else:
        result_text = f"❌ Неверно. Правильный ответ: **{correct_answer}**."
    await state.update_data(quiz_score=quiz_score)
    await callback_query.message.edit_text(
        text=f"Счет: **{quiz_score}**\n\n{result_text}",
        reply_markup=generate_quiz_feedback_keyboard(quiz_topic)
    )


# Остальные обработчики
@dp.message(UserStates.GPT_INTERFACE)
async def handle_gpt_interface(message: types.Message):
    if not message.text:
        await message.answer("Пожалуйста, отправь текстовое сообщение.")
        return
    await message.bot.send_chat_action(message.chat.id, "typing")
    response_text = await openai_client.get_chat_response([{"role": "user", "content": message.text}])
    await message.answer(response_text, reply_markup=generate_end_keyboard())


@dp.callback_query(F.data.startswith("talk_start_"), UserStates.TALK_MODE)
async def handle_talk_start(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    personality_key = callback_query.data.split('_')[-1]
    prompt = PERSONALITIES.get(personality_key, "Ты — полезный ассистент.")
    await state.update_data(
        talk_prompt=prompt,
        chat_history=[{"role": "system", "content": prompt}]
    )
    await callback_query.message.answer(
        f"Теперь ты говоришь с **{personality_key.replace('_', ' ').title()}**.\n\nНапиши свое сообщение, чтобы начать разговор.",
        reply_markup=generate_end_keyboard()
    )


@dp.message(UserStates.TALK_MODE)
async def handle_talk_message(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    chat_history = user_data.get('chat_history')
    if not chat_history:
        await message.answer("Пожалуйста, сначала выбери личность.", reply_markup=generate_talk_menu_keyboard())
        return
    chat_history.append({"role": "user", "content": message.text})
    await message.bot.send_chat_action(message.chat.id, "typing")
    response_text = await openai_client.get_chat_response(chat_history)
    chat_history.append({"role": "assistant", "content": response_text})
    await state.update_data(chat_history=chat_history)
    await message.answer(response_text, reply_markup=generate_end_keyboard())


@dp.callback_query(F.data == "train_from_json", UserStates.VOCABULARY_TRAINER)
async def handle_train_from_json(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    data_key = user_data.get('language_data_key')
    direction_lang = user_data.get('direction_lang')
    source_lang, target_lang = data_key.split('-')
    words = vocabulary.get(data_key, {}).get('data', {}).get('verb', [])
    if len(words) < 2 or len(words) % 2 != 0:
        await callback_query.message.answer(
            "Извините, для этого языка нет слов для тренировки. Добавьте слова, чтобы начать.",
            reply_markup=generate_vocabulary_menu_keyboard(data_key)
        )
        return
    random_index = random.randint(0, len(words) // 2 - 1) * 2
    if direction_lang == source_lang:
        original_word = words[random_index]
        correct_translation = words[random_index + 1]
    else:
        original_word = words[random_index + 1]
        correct_translation = words[random_index]

    if direction_lang == source_lang:
        all_translations = [words[i + 1] for i in range(0, len(words), 2)]
    else:
        all_translations = [words[i] for i in range(0, len(words), 2)]
    other_translations = [t for t in all_translations if t != correct_translation]
    random.shuffle(other_translations)
    incorrect_options = other_translations[:3] if len(other_translations) >= 3 else other_translations
    options = incorrect_options + [correct_translation]
    random.shuffle(options)
    await state.update_data(original_word=original_word, correct_translation=correct_translation, training_mode='json')
    await state.set_state(UserStates.TRAINING_JSON_QUESTION)
    score = user_data.get('correct_answers', 0)
    direction_text = f"{LANGUAGES_INFO[source_lang]['name']} → {LANGUAGES_INFO[target_lang]['name']}" if direction_lang == source_lang else f"{LANGUAGES_INFO[target_lang]['name']} → {LANGUAGES_INFO[source_lang]['name']}"
    await callback_query.message.answer(
        f"🧠 **Тренажер (из словаря)**\nНаправление: {direction_text}\n\nСчет: **{score}**\n\nСлово: **{original_word}**",
        reply_markup=generate_quiz_options_keyboard(options)
    )


@dp.callback_query(F.data == "train_from_gpt", UserStates.VOCABULARY_TRAINER)
async def handle_train_from_gpt(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    data_key = user_data.get('language_data_key')
    direction_lang = user_data.get('direction_lang')
    # Подтвердить выбор языка
    if not data_key or '-' not in data_key:
        await callback_query.message.answer("Сначала выберите языковую пару.", reply_markup=generate_answer_language_keyboard())
        return
    source_lang, target_lang = data_key.split('-')
    prompt = (
        f"Сгенерируй 40 уникальных пар слов-глаголов для словарного тренажёра (слово и его перевод) "
        f"по языковой паре '{source_lang}-{target_lang}'. "
        "Только глаголы, без повторов и созвучий. Предоставь ответ в формате JSON, где ключ 'verbs' содержит массив пар."
    )
    # Помощник для запроса/нормализации слов
    async def request_gpt_words() -> list:
        try:
            wait = await callback_query.message.answer("GPT генерирует слова, подождите...")
            response_json = await openai_client.get_chat_response([{"role": "user", "content": prompt}])
            start_index = response_json.find('{')
            end_index = response_json.rfind('}') + 1
            if start_index != -1 and end_index != -1:
                json_string = response_json[start_index:end_index]
                quiz_data = json.loads(json_string)
            else:
                raise ValueError("Не удалось найти JSON в ответе.")
            raw = quiz_data.get('verbs', [])
            normalized = []
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if isinstance(k, str) and isinstance(v, str):
                        normalized.append([k, v])
            elif isinstance(raw, list):
                for item in raw:
                    if isinstance(item, (list, tuple)) and len(item) == 2 and all(isinstance(x, str) for x in item):
                        normalized.append([item[0], item[1]])
                    elif isinstance(item, dict):
                        w = item.get('word') or item.get('source') or item.get('original')
                        t = item.get('translation') or item.get('target') or item.get('translated')
                        if isinstance(w, str) and isinstance(t, str):
                            normalized.append([w, t])
                    elif isinstance(item, str):
                        # Попытка разделить строку по распространенным разделителям
                        for sep in [' - ', ' — ', ':', '->', '→', ',', ';']:
                            if sep in item:
                                parts = [p.strip() for p in item.split(sep, 1)]
                                if len(parts) == 2 and parts[0] and parts[1]:
                                    normalized.append(parts)
                                    break
            # Удаление дубликатов с учётом регистра и пробелов
            seen = set()
            deduped = []
            for a, b in normalized:
                key = (a.lower().strip(), b.lower().strip())
                if key in seen:
                    continue
                seen.add(key)
                deduped.append([a.strip(), b.strip()])
            await wait.delete()
            return deduped
        except Exception as e:
            logging.error(f"Не удалось получить слова от GPT: {e}")
            return []

    async def request_gpt_words_retry() -> list:
        # Более строгий запрос на случай, если первый не сработал
        strict_prompt = (
            f"Сгенерируй 30 уникальных пар глаголов для '{source_lang}-{target_lang}'. "
            f"Ответ строго в формате JSON без пояснений: {{'verbs': [['слово_{source_lang}','перевод_{target_lang}'], ...]}}. "
            f"Без текста до или после JSON."
        )
        try:
            wait = await callback_query.message.answer("Повторная попытка генерации...")
            response_json = await openai_client.get_chat_response([{"role": "user", "content": strict_prompt}])
            start_index = response_json.find('{')
            end_index = response_json.rfind('}') + 1
            json_string = response_json[start_index:end_index]
            quiz_data = json.loads(json_string)
            raw = quiz_data.get('verbs', [])
            norm = []
            for item in raw:
                if isinstance(item, (list, tuple)) and len(item) == 2 and all(isinstance(x, str) for x in item):
                    norm.append([item[0], item[1]])
            await wait.delete()
            return norm
        except Exception as e:
            logging.error(f"Повторная попытка провалилась: {e}")
            return []

    # Основная логика получения и использования слов
    gpt_words = user_data.get('gpt_words', [])
    current_word_index = user_data.get('current_word_index', 0)
    if not gpt_words:
        gpt_words = await request_gpt_words()
        if not gpt_words:
            gpt_words = await request_gpt_words_retry()
        if not gpt_words:
            await callback_query.message.answer("Не удалось сгенерировать слова. Попробуйте ещё раз.",
                                                reply_markup=generate_vocabulary_menu_keyboard(data_key))
            return
        current_word_index = 0
        await state.update_data(gpt_words=gpt_words, current_word_index=current_word_index)

    if current_word_index >= len(gpt_words):
        # Если слова закончились, запросить новые
        gpt_words = await request_gpt_words()
        if not gpt_words:
            await callback_query.message.answer("Не удалось сгенерировать слова. Попробуйте ещё раз.",
                                                reply_markup=generate_vocabulary_menu_keyboard(data_key))
            return
        current_word_index = 0
        await state.update_data(gpt_words=gpt_words, current_word_index=current_word_index)
    if not gpt_words:
        await callback_query.message.answer("Не удалось получить слова от GPT. Попробуйте ещё раз.",
                                            reply_markup=generate_vocabulary_menu_keyboard(data_key))
        return

    word_pair = gpt_words[current_word_index]
    if not isinstance(word_pair, (list, tuple)) or len(word_pair) < 2:
        logging.error(f"Некорректная пара слов от GPT: {word_pair}")
        await state.update_data(current_word_index=current_word_index + 1)
        await handle_train_from_gpt(callback_query, state)
        return
    if direction_lang == source_lang:
        original_word = word_pair[0]
        correct_translation = word_pair[1]
    else:
        original_word = word_pair[1]
        correct_translation = word_pair[0]
    all_translations = [t[1] for t in gpt_words] if direction_lang == source_lang else [t[0] for t in gpt_words]
    other_translations = [t for t in all_translations if t != correct_translation]
    random.shuffle(other_translations)
    incorrect_options = other_translations[:3]
    options = incorrect_options + [correct_translation]
    # Гарантируем минимум 4 варианта
    while len(options) < 4:
        filler = f"{correct_translation}_вариант{len(options)+1}"
        if filler not in options:
            options.append(filler)
    random.shuffle(options)
    await state.update_data(
        original_word=original_word,
        correct_translation=correct_translation,
        training_mode='gpt',
        current_word_index=current_word_index + 1
    )
    await state.set_state(UserStates.TRAINING_GPT_QUESTION)
    score = user_data.get('correct_answers', 0)
    direction_text = f"{LANGUAGES_INFO[source_lang]['name']} → {LANGUAGES_INFO[target_lang]['name']}" if direction_lang == source_lang else f"{LANGUAGES_INFO[target_lang]['name']} → {LANGUAGES_INFO[source_lang]['name']}"
    await callback_query.message.answer(
        f"🧠 **Тренажер (от GPT)**\nНаправление: {direction_text}\n\nСчет: **{score}**\n\nСлово: **{original_word}**",
        reply_markup=generate_quiz_options_keyboard(options)
    )


@dp.callback_query(F.data.startswith("quiz_answer_"), UserStates.TRAINING_GPT_QUESTION)
async def handle_gpt_training_answer(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    correct_translation = user_data.get('correct_translation')
    user_answer = callback_query.data.split('_', 2)[-1]
    data_key = user_data.get('language_data_key')
    score = user_data.get('correct_answers', 0)
    if user_answer.strip().lower() == correct_translation.strip().lower():
        score += 1
        result_text = f"✅ Верно! Правильный ответ: **{correct_translation}**."
    else:
        result_text = f"❌ Неверно. Правильный ответ: **{correct_translation}**."
    await state.update_data(correct_answers=score)
    await callback_query.message.edit_text(
        f"Счет: **{score}**\n\n{result_text}",
        reply_markup=generate_training_feedback_keyboard('gpt', data_key)
    )


@dp.callback_query(F.data == "continue_gpt", UserStates.TRAINING_GPT_QUESTION)
async def handle_continue_gpt(callback_query: types.CallbackQuery, state: FSMContext):
    # Просто генерируем новый вопрос из GPT
    await handle_train_from_gpt(callback_query, state)


@dp.callback_query(F.data.startswith("show_vocabulary_menu_from_training_"), UserStates.TRAINING_GPT_QUESTION)
async def handle_show_vocabulary_menu_from_training_gpt(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    data_key = user_data.get('language_data_key')
    await state.set_state(UserStates.VOCABULARY_TRAINER)
    await callback_query.message.edit_text(
        "Тренажер завершен. Вы вернулись в меню словаря.",
        reply_markup=generate_vocabulary_menu_keyboard(data_key)
    )


@dp.callback_query(F.data.startswith("quiz_answer_"), UserStates.TRAINING_JSON_QUESTION)
async def handle_json_training_answer(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    correct_translation = user_data.get('correct_translation')
    user_answer = callback_query.data.split('_', 2)[-1]
    data_key = user_data.get('language_data_key')
    score = user_data.get('correct_answers', 0)
    if user_answer.strip().lower() == correct_translation.strip().lower():
        score += 1
        result_text = f"✅ Верно! Правильный ответ: **{correct_translation}**."
    else:
        result_text = f"❌ Неверно. Правильный ответ: **{correct_translation}**."
    await state.update_data(correct_answers=score)
    await callback_query.message.edit_text(
        f"Счет: **{score}**\n\n{result_text}",
        reply_markup=generate_training_feedback_keyboard('json', data_key)
    )


@dp.callback_query(F.data == "continue_json", UserStates.TRAINING_JSON_QUESTION)
async def handle_continue_json(callback_query: types.CallbackQuery, state: FSMContext):
    # Просто генерируем новый вопрос из локального словаря
    await handle_train_from_json(callback_query, state)


@dp.callback_query(F.data.startswith("show_vocabulary_menu_from_training_"), UserStates.TRAINING_JSON_QUESTION)
async def handle_show_vocabulary_menu_from_training_json(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    data_key = user_data.get('language_data_key')
    await state.set_state(UserStates.VOCABULARY_TRAINER)
    await callback_query.message.edit_text(
        "Тренажер завершен. Вы вернулись в меню словаря.",
        reply_markup=generate_vocabulary_menu_keyboard(data_key)
    )

@dp.callback_query(F.data == "add_word", UserStates.VOCABULARY_TRAINER)
async def handle_add_word_start(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    # Установим флаг сценария добавления слова и спросим язык, на котором будет введено слово
    await state.update_data(pending_add_word=True, input_lang=None)
    await callback_query.message.answer(
        "На каком языке вы введете слово?",
        reply_markup=generate_add_input_language_keyboard()
    )


@dp.callback_query(F.data.in_({"add_lang_en", "add_lang_sv", "add_lang_ru"}), UserStates.VOCABULARY_TRAINER)
async def handle_add_word_set_input_language(callback_query: types.CallbackQuery, state: FSMContext):
    # Этот обработчик также используется для выбора языка ввода в добавлении слова
    data = await state.get_data()
    pending_add = data.get('pending_add_word')
    code = callback_query.data.split('_')[-1]
    if pending_add:
        await callback_query.answer()
        if code == 'en':
            await state.update_data(input_lang='en', language_data_key='ru-en')
            await state.set_state(UserStates.ADD_WORD_ORIGINAL)
            await callback_query.message.answer(
                f"Введите слово на Английском языке:", reply_markup=generate_cancel_keyboard('ru-en')
            )
        elif code == 'sv':
            await state.update_data(input_lang='sv', language_data_key='ru-sv')
            await state.set_state(UserStates.ADD_WORD_ORIGINAL)
            await callback_query.message.answer(
                f"Введите слово на Шведском языке:", reply_markup=generate_cancel_keyboard('ru-sv')
            )
        else:
            await state.update_data(input_lang='ru')
            await callback_query.message.edit_text(
                "Выберите языковую пару для сохранения:", reply_markup=generate_russian_pair_keyboard()
            )
    else:
        # Если не в процессе добавления, переадресуем в основной выбор (первичный выбор ответа)
        return


@dp.callback_query(F.data.startswith("set_pair_"), UserStates.VOCABULARY_TRAINER)
async def handle_add_word_set_pair_after_ru(callback_query: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if not data.get('pending_add_word'):
        return  # другой сценарий выбора пары уже обработан выше
    await callback_query.answer()
    pair = callback_query.data[len("set_pair_"):]
    await state.update_data(language_data_key=pair)
    await state.set_state(UserStates.ADD_WORD_ORIGINAL)
    await callback_query.message.edit_text(
        f"Введите слово на Русском языке:", reply_markup=generate_cancel_keyboard(pair)
    )


@dp.message(UserStates.ADD_WORD_ORIGINAL)
async def handle_add_word_original(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    data_key = user_data.get('language_data_key')
    input_lang = user_data.get('input_lang')
    source_lang, target_lang = data_key.split('-')
    user_word = message.text.strip()
    # Построим универсальный промпт: верни оба поля для пары
    if data_key == 'ru-en':
        expected = "{'ru': '...', 'en': '...'}"
    else:
        expected = "{'ru': '...', 'sv': '...'}"
    prompt = (
        f"Определи язык слова '{user_word}' и верни JSON с корректной парой переводов для пары {data_key}. "
        f"Если введённое слово на русском, подбери точный перевод на второй язык; если на втором языке — подбери точный русский перевод. "
        f"Ответ строго JSON без пояснений, формат: {expected}. Если слово не найдено, верни {{'error':'...'}}."
    )
    try:
        await message.bot.send_chat_action(message.chat.id, "typing")
        response_json = await openai_client.get_chat_response([{"role": "user", "content": prompt}])
        json_str = response_json[response_json.find('{'):response_json.rfind('}')+1]
        response_data = json.loads(json_str)
        if 'error' in response_data:
            await message.answer(
                f"❌ Извините, не удалось найти перевод для этого слова. Пожалуйста, попробуйте другое слово.")
            return
        if data_key == 'ru-en':
            original_word = response_data.get('ru')
            translation = response_data.get('en')
        else:
            original_word = response_data.get('ru')
            translation = response_data.get('sv')
        await state.update_data(temp_original=original_word, temp_translation=translation)
        await state.set_state(UserStates.ADD_WORD_CONFIRM)
        await message.answer(
            f"GPT предлагает добавить: **{original_word}** -> **{translation}**\n\nЭто верно?",
            reply_markup=generate_add_word_confirmation_keyboard()
        )
    except (json.JSONDecodeError, ValueError) as e:
        logging.error(f"Не удалось разобрать данные от GPT при добавлении слова: {e}")
        await message.answer("Произошла ошибка при обработке. Пожалуйста, попробуйте ещё раз.",
                             reply_markup=generate_cancel_keyboard(data_key))


@dp.callback_query(F.data == "confirm_add_word", UserStates.ADD_WORD_CONFIRM)
async def handle_confirm_add_word(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    original_word = user_data.get('temp_original')
    translation = user_data.get('temp_translation')
    lang_code = user_data.get('language_data_key')
    # Приводим порядок: для ru-en и ru-sv всегда [ru, en/sv]
    if lang_code not in vocabulary:
        vocabulary[lang_code] = SUPPORTED_LANGUAGES.get(lang_code, {'name': 'Неизвестный'})
        if 'data' not in vocabulary[lang_code]:
            vocabulary[lang_code]['data'] = {}
    if 'data' not in vocabulary[lang_code]:
        vocabulary[lang_code]['data'] = {}
    if 'verb' not in vocabulary[lang_code]['data'] or not isinstance(vocabulary[lang_code]['data']['verb'], list):
        vocabulary[lang_code]['data']['verb'] = []
    vocabulary[lang_code]['data']['verb'].append(original_word)
    vocabulary[lang_code]['data']['verb'].append(translation)
    save_vocabulary(vocabulary)
    await state.update_data(pending_add_word=False, input_lang=None, temp_original=None, temp_translation=None)
    await state.set_state(UserStates.VOCABULARY_TRAINER)
    await callback_query.message.edit_text(
        f"Слово **{original_word}** и его перевод **{translation}** успешно добавлены! 🎉",
        reply_markup=generate_vocabulary_menu_keyboard(lang_code)
    )


@dp.callback_query(F.data == "add_word_cancel", UserStates.ADD_WORD_CONFIRM)
async def handle_cancel_add_word_confirm(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    user_data = await state.get_data()
    lang_code = user_data.get('language_data_key')
    await state.update_data(pending_add_word=False, input_lang=None, temp_original=None, temp_translation=None)
    await state.set_state(UserStates.VOCABULARY_TRAINER)
    await callback_query.message.edit_text(
        "Добавление слова отменено.",
        reply_markup=generate_vocabulary_menu_keyboard(lang_code)
    )


@dp.message(F.text.startswith("Отмена_"))
async def handle_cancel_with_language(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state:
        lang_code = message.text.split('_')[1]
        await state.set_state(UserStates.VOCABULARY_TRAINER)
        await message.answer(
            "Действие отменено.",
            reply_markup=generate_vocabulary_menu_keyboard(lang_code)
        )
    else:
        await message.answer("Нет активных действий для отмены.", reply_markup=ReplyKeyboardRemove())
        await handle_start_command(message, state)


@dp.message(F.text == "Отмена")
async def handle_cancel(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state:
        await state.clear()
        await message.answer("Действие отменено.", reply_markup=ReplyKeyboardRemove())
        await handle_start_command(message, state)
    else:
        await message.answer("Нет активных действий для отмены.", reply_markup=ReplyKeyboardRemove())
        await handle_start_command(message, state)


# Главная точка входа
async def main():
    try:
        logging.info("Запуск бота...")
        await dp.start_polling(bot)
    except Exception as e:
        logging.critical(f"Произошла ошибка при запуске бота: {e}")


if __name__ == "__main__":
    if not all([BOT_TOKEN, OPENAI_TOKEN]):
        logging.error("Отсутствуют необходимые токены. Пожалуйста, проверьте файлы настроек.")
    else:
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            logging.info("Бот остановлен пользователем.")
        except Exception as e:
            logging.error(f"Произошла непредвиденная ошибка во время выполнения: {e}")