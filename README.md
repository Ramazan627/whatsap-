## Green API WhatsApp Mass Sender (async)

Минимальный модуль для массовых рассылок WhatsApp через Green API:
- **Отправка сообщений** (`send_message`)
- **Проверка статуса доставки** (`check_delivery_status`)
- **Массовая рассылка с интервалами и подсчётом доставленных** (`run_mass_sending`)

### Возможности
- Асинхронные HTTP-запросы на основе `aiohttp`
- Безопасная конфигурация из переменных окружения через `python-dotenv`
- Логирование процессов и ошибок (`logging`)
- Ретраи при сетевых сбоях и ответах 429/5xx

### Установка
```bash
pip install -r requirements.txt
```

### Конфигурация
Создайте файл `.env` в корне проекта (или используйте `ENV.EXAMPLE` как шаблон):
```
GREEN_API_ID_INSTANCE=1105314911
GREEN_API_API_TOKEN=your_api_token
```

Параметры соответствуют примеру URL:
```
https://<idInstance>.api.green-api.com
```

### Использование
Импортируйте функции из пакета `green_api` и запускайте из асинхронного контекста.

1) Отправка одного сообщения и проверка статуса доставки:
```python
import asyncio
from green_api import send_message, check_delivery_status

async def main():
    message_id = await send_message("79001234567", "Привет от Green API")
    status = await check_delivery_status(message_id)
    print("status:", status)

asyncio.run(main())
```

2) Массовая рассылка с интервалом 1-2 секунды между запросами и подсчётом доставленных:
```python
import asyncio
from green_api import run_mass_sending

async def main():
    phones = ["79001234567", "79007654321"]
    delivered = await run_mass_sending(phones, "Сообщение для рассылки")
    print("delivered:", delivered)

asyncio.run(main())
```

### Примечания по форматам
- `send_message` автоматически формирует `chatId` как `<phone>@c.us`
- `check_delivery_status` возвращает строковый статус (например, `delivered`)

### Логи
По умолчанию уровень логирования — `INFO`. Можно переопределить перед запуском:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Структура
- `green_api/mass_sender.py` — реализация клиента и функций
- `green_api/__init__.py` — публичные экспорты
- `requirements.txt` — зависимости
- `ENV.EXAMPLE` — пример переменных окружения


