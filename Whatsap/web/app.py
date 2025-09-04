import os
import asyncio
from typing import List

from aiohttp import web
from dotenv import load_dotenv

from green_api import run_mass_sending


async def index(request: web.Request) -> web.Response:
    return web.Response(text=INDEX_HTML, content_type="text/html", charset="utf-8")


async def send_handler(request: web.Request) -> web.Response:
    data = await request.post()
    message = (data.get("message") or "").strip()
    phones_raw = (data.get("phones") or "").strip()
    if not message or not phones_raw:
        return web.json_response({"ok": False, "error": "message and phones are required"}, status=400)
    phones: List[str] = [p.strip() for p in phones_raw.replace("\r", "").split("\n") if p.strip()]
    delivered = await run_mass_sending(phones, message)
    return web.json_response({"ok": True, "delivered": delivered, "total": len(phones)})


def create_app() -> web.Application:
    load_dotenv()
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_post("/send", send_handler)
    return app


INDEX_HTML = """
<!doctype html>
<html lang="ru">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>WhatsApp Mass Sender</title>
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif; margin: 24px; }
      .container { max-width: 720px; margin: 0 auto; }
      textarea, input, button { width: 100%; font-size: 16px; padding: 10px; margin: 8px 0; }
      button { cursor: pointer; background: #0d6efd; color: #fff; border: none; border-radius: 6px; padding: 12px; }
      button:disabled { background: #888; }
      .row { display: grid; grid-template-columns: 1fr; gap: 12px; }
      .card { border: 1px solid #eee; border-radius: 8px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }
      .muted { color: #666; font-size: 14px; }
      .success { color: #0a8; }
      .error { color: #c00; }
      label { font-weight: 600; }
      footer { margin-top: 24px; }
    </style>
  </head>
  <body>
    <div class="container">
      <h2>WhatsApp Mass Sender</h2>
      <div class="card">
        <div class="row">
          <div>
            <label>Сообщение</label>
            <textarea id="message" rows="4" placeholder="Текст сообщения..."></textarea>
          </div>
          <div>
            <label>Номера (по одному в строке)</label>
            <textarea id="phones" rows="4" placeholder="79001234567\n79007654321"></textarea>
          </div>
          <div>
            <button id="sendBtn">Отправить</button>
          </div>
          <div class="muted">Интервал отправки: 1–2 секунды. Проверка доставки 404 игнорируется.</div>
          <div id="result" class="muted"></div>
        </div>
      </div>
      <footer class="muted">Задайте креды через переменные окружения: GREEN_API_ID_INSTANCE, GREEN_API_API_TOKEN, (опц.) GREEN_API_BASE_URL.</footer>
    </div>

    <script>
      const btn = document.getElementById('sendBtn');
      const result = document.getElementById('result');
      async function send() {
        btn.disabled = true; result.textContent = 'Отправка...';
        const message = document.getElementById('message').value;
        const phones = document.getElementById('phones').value;
        try {
          const resp = await fetch('/send', { method: 'POST', body: new URLSearchParams({message, phones}) });
          const ct = resp.headers.get('content-type') || '';
          if (!resp.ok) {
            const text = await resp.text();
            result.innerHTML = `<span class="error">Ошибка ${resp.status}:</span> ${text.substring(0,300)}`;
            return;
          }
          if (ct.includes('application/json')) {
            const data = await resp.json();
            if (data.ok) {
              result.innerHTML = `<span class="success">Готово.</span> Доставлено: ${data.delivered}/${data.total}`;
            } else {
              result.innerHTML = `<span class="error">Ошибка:</span> ${data.error || 'неизвестно'}`;
            }
          } else {
            const text = await resp.text();
            result.innerHTML = `<span class="error">Неожиданный ответ:</span> ${text.substring(0,300)}`;
          }
        } catch (e) {
          result.innerHTML = `<span class="error">Ошибка сети:</span> ${e}`;
        } finally {
          btn.disabled = false;
        }
      }
      btn.addEventListener('click', send);
    </script>
  </body>
  </html>
"""


def main() -> None:
    app = create_app()
    web.run_app(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8080")))


if __name__ == "__main__":
    main()


