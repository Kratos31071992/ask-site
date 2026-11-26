import json
import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

MAIL_TO = os.environ.get("ASK_MAIL_TO", "ask-nnov@yandex.ru")
SMTP_HOST = os.environ.get("ASK_SMTP_HOST", "smtp.yandex.ru")
SMTP_PORT = int(os.environ.get("ASK_SMTP_PORT", "465"))
SMTP_USER = os.environ.get("ASK_SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("ASK_SMTP_PASSWORD", "")

MAX_BODY = 64 * 1024


def send_lead_email(name: str, contact: str, message: str) -> None:
    if not SMTP_USER or not SMTP_PASSWORD:
        raise RuntimeError("SMTP is not configured")

    email = EmailMessage()
    email["From"] = SMTP_USER
    email["To"] = MAIL_TO
    email["Subject"] = f"Заявка с сайта АСК — {name or contact}"
    email.set_content(
        "Новая заявка с сайта\n\n"
        f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
        f"Имя: {name or '—'}\n"
        f"Контакт: {contact}\n\n"
        f"Описание задачи:\n{message or '—'}\n"
    )

    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15) as smtp:
        smtp.login(SMTP_USER, SMTP_PASSWORD)
        smtp.send_message(email)


class SiteHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/request":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            self._json_response(400, {"ok": False, "error": "invalid length"})
            return

        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._json_response(400, {"ok": False, "error": "invalid json"})
            return

        name = str(data.get("name", "")).strip()[:100]
        contact = str(data.get("contact", "")).strip()[:150]
        message = str(data.get("message", "")).strip()[:3000]

        if str(data.get("company", "")):
            self._json_response(200, {"ok": True})
            return

        if not contact:
            self._json_response(400, {"ok": False, "error": "contact required"})
            return

        try:
            send_lead_email(name, contact, message)
        except RuntimeError:
            self._json_response(503, {"ok": False, "error": "smtp not configured"})
            return
        except Exception as exc:
            print(f"Ошибка отправки письма: {exc}")
            self._json_response(502, {"ok": False, "error": "smtp error"})
            return

        print(f"Заявка отправлена: {name or '—'}, {contact}")
        self._json_response(200, {"ok": True})

    def _json_response(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    handler = partial(SiteHandler, directory=str(BASE_DIR))
    server = ThreadingHTTPServer(("0.0.0.0", port), handler)
    print(f"Сайт запущен: http://localhost:{port}")
    if not SMTP_USER or not SMTP_PASSWORD:
        print(
            "Внимание: отправка заявок на почту не настроена. "
            "Задайте переменные окружения ASK_SMTP_USER и ASK_SMTP_PASSWORD."
        )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
