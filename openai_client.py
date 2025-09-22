import aiohttp
import json
import logging
import base64
from typing import Dict, Any

from config import OPENAI_TOKEN, GPT_MODEL, WHISPER_MODEL, IMAGE_MODEL

logging.basicConfig(level=logging.INFO)


class OpenAIAPIClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    async def get_chat_response(self, messages: list, model: str = GPT_MODEL) -> str:
        url = f"{self.base_url}/chat/completions"

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
        }

        # Настройки для разных моделей
        if "gpt-4o" in model.lower() or "gpt-4-turbo" in model.lower():
            last_content = messages[-1].get('content') if isinstance(messages[-1], dict) else None
            if isinstance(last_content, str) and "json" in last_content.lower():
                payload["response_format"] = {"type": "json_object"}
            else:
                payload["response_format"] = {"type": "text"}

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=65)) as session:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    return data['choices'][0]['message']['content'].strip()
        except aiohttp.ClientResponseError as e:
            logging.error(f"HTTP ошибка: {e.status} - {str(e)}")
            return "Произошла ошибка API. Пожалуйста, попробуйте позже."
        except Exception as e:
            logging.error(f"Неожиданная ошибка: {e}")
            return "Произошла непредвиденная ошибка."

    async def transcribe_audio(self, audio_file_bytes: bytes, model: str = WHISPER_MODEL) -> str:
        url = f"{self.base_url}/audio/transcriptions"

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=130)) as session:
                data = aiohttp.FormData()
                data.add_field('file', audio_file_bytes, filename='voice.ogg', content_type='audio/ogg')
                data.add_field('model', model)

                async with session.post(url, headers={"Authorization": f"Bearer {self.api_key}"}, data=data) as response:
                    response.raise_for_status()
                    result = await response.json()
                    return result['text']
        except aiohttp.ClientResponseError as e:
            logging.error(f"HTTP ошибка при транскрибировании: {e.status} - {str(e)}")
            return "Произошла ошибка API при распознавании речи."
        except Exception as e:
            logging.error(f"Неожиданная ошибка при транскрибировании: {e}")
            return "Произошла непредвиденная ошибка при транскрибировании."

    async def generate_audio_from_text(self, text: str, voice: str = "nova") -> bytes:
        url = f"{self.base_url}/audio/speech"
        payload = {
            "model": "tts-1",
            "input": text,
            "voice": voice
        }

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=65)) as session:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    return await response.read()
        except aiohttp.ClientResponseError as e:
            logging.error(f"HTTP ошибка при генерации аудио: {e.status} - {str(e)}")
            return b""
        except Exception as e:
            logging.error(f"Неожиданная ошибка при генерации аудио: {e}")
            return b""

    async def describe_image(self, image_url: str, prompt: str = "Опиши это изображение в деталях.") -> str:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": IMAGE_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 500
        }

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=95)) as session:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    return data['choices'][0]['message']['content'].strip()
        except aiohttp.ClientResponseError as e:
            logging.error(f"HTTP ошибка при распознавании изображения: {e.status} - {str(e)}")
            return "Произошла ошибка API при описании изображения."
        except Exception as e:
            logging.error(f"Неожиданная ошибка при распознавании изображения: {e}")
            return "Произошла непредвиденная ошибка при распознавании изображения."

    async def describe_image_bytes(self, image_bytes: bytes, mime: str = "image/jpeg", prompt: str = "Опиши это изображение в деталях.") -> str:
        url = f"{self.base_url}/chat/completions"
        b64 = base64.b64encode(image_bytes).decode("ascii")
        data_url = f"data:{mime};base64,{b64}"
        payload = {
            "model": IMAGE_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": data_url}
                        }
                    ]
                }
            ],
            "max_tokens": 500
        }
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=95)) as session:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    return data['choices'][0]['message']['content'].strip()
        except aiohttp.ClientResponseError as e:
            logging.error(f"HTTP ошибка при распознавании изображения (bytes): {e.status} - {str(e)}")
            return "Произошла ошибка API при описании изображения."
        except Exception as e:
            logging.error(f"Неожиданная ошибка при распознавании изображения (bytes): {e}")
            return "Произошла непредвиденная ошибка при распознавании изображения."