import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request

from src.config_service import BotConfigService
from src.telegram_service import BotNotReadyError, TelegramBotManager


load_dotenv()

PORT = int(os.getenv("PORT", "3000"))
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
START_MESSAGE = os.getenv(
    "START_MESSAGE",
    "Halo, selamat datang! Silakan kirim pesan Anda.",
)
API_KEY = os.getenv("API_KEY", "").strip()
BOT_CONFIG_PATH = os.getenv("BOT_CONFIG_PATH", "data/bot-config.json")

config_service = BotConfigService(
    config_path=str(Path(BOT_CONFIG_PATH)),
    default_start_message=START_MESSAGE,
)
bot_manager = TelegramBotManager(BOT_TOKEN, config_service) if BOT_TOKEN else None

app = Flask(__name__)


@app.before_request
def api_key_middleware():
    is_health_endpoint = request.path.rstrip("/") == "/api/health"

    if request.path.startswith("/api") and not is_health_endpoint and API_KEY:
        key = request.headers.get("x-api-key")
        if key != API_KEY:
            return jsonify({"success": False, "message": "API key tidak valid."}), 401


@app.get("/api/health")
def health_check():
    return jsonify(
        {
            "success": True,
            "message": "Telegram bot API berjalan normal.",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "botReady": bool(bot_manager and bot_manager.ready),
        }
    )


@app.post("/api/messages/send")
def send_message():
    if bot_manager is None or not bot_manager.ready:
        return (
            jsonify(
                {
                    "success": False,
                    "message": "Telegram bot belum siap. Coba lagi beberapa saat.",
                }
            ),
            503,
        )

    chat_id = ""
    message = None
    attachment_url = None
    attachment_type = None
    attachment_file = None

    if request.is_json:
        payload = request.get_json(silent=True) or {}
        chat_id = str(payload.get("chatId", "")).strip()
        message = payload.get("message")
        attachment_url = payload.get("attachmentUrl")
        attachment_type = payload.get("attachmentType")
    else:
        chat_id = str(request.form.get("chatId", "")).strip()
        message = request.form.get("message")
        attachment_url = request.form.get("attachmentUrl")
        attachment_type = request.form.get("attachmentType")
        attachment_file = request.files.get("attachment")

    if not chat_id:
        return jsonify({"success": False, "message": "chatId wajib diisi."}), 400

    try:
        result = bot_manager.send_message_payload(
            chat_id=chat_id,
            message=message,
            attachment_file=attachment_file,
            attachment_url=attachment_url,
            attachment_type=attachment_type,
        )
        return jsonify(
            {
                "success": True,
                "message": "Pesan berhasil dikirim.",
                "data": {
                    "chatId": result["response"].chat.id,
                    "messageId": result["response"].message_id,
                    "type": result["type"],
                },
            }
        )
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400
    except BotNotReadyError as error:
        return jsonify({"success": False, "message": str(error)}), 503
    except Exception as error:  # noqa: BLE001
        return jsonify({"success": False, "message": f"Error Telegram: {error}"}), 502


@app.get("/api/config/start-message")
def get_start_message():
    start_message = config_service.get_start_message()
    return jsonify({"success": True, "data": {"startMessage": start_message}})


@app.put("/api/config/start-message")
def update_start_message():
    body = request.get_json(silent=True) or {}
    message = body.get("message", "")

    try:
        updated = config_service.set_start_message(message)
    except ValueError as error:
        return jsonify({"success": False, "message": str(error)}), 400

    return jsonify(
        {
            "success": True,
            "message": "Start message berhasil diubah.",
            "data": {
                "startMessage": updated,
            },
        }
    )


def start_services() -> None:
    if not BOT_TOKEN:
        print("BOT_TOKEN belum diisi. API tetap berjalan, tetapi fitur Telegram bot tidak aktif.")
        return

    if bot_manager is not None:
        bot_manager.start()


def stop_services() -> None:
    if bot_manager is not None:
        bot_manager.stop()
