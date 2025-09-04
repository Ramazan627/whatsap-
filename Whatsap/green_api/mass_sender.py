import os
import asyncio
import logging
import random
from typing import Any, Dict, List, Optional

import aiohttp
from dotenv import load_dotenv


# Инициализация логирования
logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


class GreenAPIClient:
    """Клиент Green API с асинхронными методами и ретраями."""

    def __init__(
        self,
        id_instance: str,
        api_token: str,
        *,
        request_timeout_seconds: float = 30.0,
        max_retries: int = 3,
        initial_backoff_seconds: float = 1.0,
        backoff_multiplier: float = 2.0,
        session: Optional[aiohttp.ClientSession] = None,
        base_url_override: Optional[str] = None,
    ) -> None:
        self.id_instance = id_instance
        self.api_token = api_token
        # Согласно примеру пользователя или через явный override
        self.base_url = (
            base_url_override
            if base_url_override
            else f"https://{id_instance}.api.green-api.com"
        )
        self._request_timeout_seconds = request_timeout_seconds
        self._max_retries = max_retries
        self._initial_backoff_seconds = initial_backoff_seconds
        self._backoff_multiplier = backoff_multiplier
        self._session_external = session is not None
        self._session = session

    async def __aenter__(self) -> "GreenAPIClient":
        if self._session is None:
            timeout = aiohttp.ClientTimeout(total=self._request_timeout_seconds)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._session and not self._session_external:
            await self._session.close()

    @property
    def session(self) -> aiohttp.ClientSession:
        if self._session is None or (isinstance(self._session, aiohttp.ClientSession) and self._session.closed):
            # Ленивая инициализация для вызовов без контекст-менеджера
            timeout = aiohttp.ClientTimeout(total=self._request_timeout_seconds)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def _request_with_retry(
        self,
        method: str,
        url: str,
        *,
        json: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        attempt = 0
        backoff = self._initial_backoff_seconds
        last_error: Optional[BaseException] = None
        while attempt <= self._max_retries:
            try:
                async with self.session.request(method, url, json=json) as resp:
                    text = await resp.text()
                    if resp.status >= 200 and resp.status < 300:
                        if text:
                            return await resp.json()
                        return {}
                    # Ретраим 429 и 5xx
                    if resp.status == 429 or 500 <= resp.status < 600:
                        logger.warning(
                            "HTTP %s при запросе %s. Тело: %s. Попытка %d/%d",
                            resp.status,
                            url,
                            text,
                            attempt + 1,
                            self._max_retries,
                        )
                        last_error = RuntimeError(f"HTTP {resp.status}: {text}")
                    else:
                        # Неретрайбл ошибка
                        raise RuntimeError(f"HTTP {resp.status}: {text}")
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                last_error = e
                logger.warning(
                    "Сетевая ошибка при запросе %s: %s. Попытка %d/%d",
                    url,
                    repr(e),
                    attempt + 1,
                    self._max_retries,
                )

            # Ретраим если ещё есть попытки
            attempt += 1
            if attempt <= self._max_retries:
                await asyncio.sleep(backoff)
                backoff *= self._backoff_multiplier

        assert last_error is not None
        raise last_error

    async def send_message(self, phone_number: str, text: str) -> str:
        """Отправляет сообщение и возвращает idMessage."""
        # Официальные пути Green API используют /waInstance{ID}/sendMessage/{token}
        url = (
            f"{self.base_url}/waInstance{self.id_instance}/sendMessage/{self.api_token}"
        )
        payload = {
            "chatId": f"{phone_number}@c.us",
            "message": text,
        }

        data = await self._request_with_retry("POST", url, json=payload)
        id_message = data.get("idMessage")
        if not id_message:
            raise RuntimeError("Отсутствует idMessage в ответе API")
        logger.info("Сообщение отправлено на %s (idMessage=%s)", phone_number, id_message)
        return id_message

    async def check_delivery_status(self, message_id: str) -> str:
        """Возвращает статус доставки сообщения по idMessage."""
        url = (
            f"{self.base_url}/waInstance{self.id_instance}/getMessageInfo/{self.api_token}"
        )
        payload = {"idMessage": message_id}
        data = await self._request_with_retry("POST", url, json=payload)
        status = data.get("status") or data.get("statusMessage") or data.get("messageStatus")
        if not status:
            # Нормализуем отсутствие статуса в ответе
            status = "unknown"
        logger.info("Статус доставки idMessage=%s: %s", message_id, status)
        return status


# Глобальный клиент, инициализируем из .env на первом обращении
_client: Optional[GreenAPIClient] = None


def _get_client() -> GreenAPIClient:
    global _client
    if _client is None:
        load_dotenv()
        id_instance = os.getenv("GREEN_API_ID_INSTANCE") or os.getenv("idInstance")
        api_token = os.getenv("GREEN_API_API_TOKEN") or os.getenv("apiToken")
        base_url_override = os.getenv("GREEN_API_BASE_URL") or os.getenv("apiUrl")
        if not id_instance or not api_token:
            raise RuntimeError(
                "Не заданы переменные окружения GREEN_API_ID_INSTANCE и GREEN_API_API_TOKEN"
            )
        _client = GreenAPIClient(
            id_instance=id_instance,
            api_token=api_token,
            base_url_override=base_url_override,
        )
    return _client


async def send_message(phone_number: str, text: str) -> str:
    """Асинхронно отправляет сообщение. Возвращает idMessage."""
    client = _get_client()
    async with client:
        return await client.send_message(phone_number, text)


async def check_delivery_status(message_id: str) -> str:
    """Асинхронно возвращает статус доставки (например, 'delivered')."""
    client = _get_client()
    async with client:
        return await client.check_delivery_status(message_id)


async def run_mass_sending(phone_list: List[str], message_text: str) -> int:
    """
    Запускает массовую рассылку.
    - Отправляет сообщения с интервалом 1-2 секунды между запросами
    - Возвращает количество сообщений со статусом "delivered"
    """
    client = _get_client()
    delivered_count = 0
    message_ids: List[str] = []

    async with client:
        # Отправка с паузами 1-2 сек
        for index, phone in enumerate(phone_list):
            try:
                msg_id = await client.send_message(phone, message_text)
                message_ids.append(msg_id)
            except Exception as e:
                logger.error("Ошибка отправки на %s: %s", phone, repr(e))
            # Интервал между запросами 1-2 секунды
            if index < len(phone_list) - 1:
                await asyncio.sleep(random.uniform(1, 2))

        # Проверка доставки с несколькими попытками опроса
        # В реальном мире статус может прийти не сразу. Подождём и перепроверим несколько раз.
        max_checks = 5
        delay_between_checks_seconds = 2.0
        pending: Dict[str, Optional[str]] = {mid: None for mid in message_ids}

        try:
            for _ in range(max_checks):
                if not pending:
                    break
                to_remove: List[str] = []
                for mid in list(pending.keys()):
                    try:
                        status = await client.check_delivery_status(mid)
                        pending[mid] = status
                        if status == "delivered":
                            delivered_count += 1
                            to_remove.append(mid)
                        elif status in {"failed", "notDelivered", "undelivered"}:
                            to_remove.append(mid)
                    except Exception as e:
                        # Игнорируем 404 на getMessageInfo как не критичную ситуацию
                        if "HTTP 404" in str(e):
                            logger.debug("Статус %s недоступен (404), игнорируем", mid)
                        else:
                            logger.error("Ошибка проверки статуса %s: %s", mid, repr(e))
                for mid in to_remove:
                    pending.pop(mid, None)
                if pending:
                    await asyncio.sleep(delay_between_checks_seconds)
        except asyncio.CancelledError:
            logger.warning("run_mass_sending: задача отменена, возвращаю текущий счетчик доставленных: %d", delivered_count)

    logger.info("Массовая рассылка завершена. Доставлено: %d", delivered_count)
    return delivered_count


__all__ = [
    "send_message",
    "check_delivery_status",
    "run_mass_sending",
    "GreenAPIClient",
]


