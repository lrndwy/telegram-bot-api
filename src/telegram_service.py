import mimetypes
import threading
from io import BytesIO
from urllib.parse import urlparse

import telebot


VALID_ATTACHMENT_TYPES = {
    "photo",
    "video",
    "audio",
    "voice",
    "animation",
    "document",
}


class BotNotReadyError(Exception):
    pass


def normalize_attachment_type(attachment_type: str | None) -> str | None:
    if not attachment_type:
        return None

    normalized = attachment_type.lower().strip()
    return normalized if normalized in VALID_ATTACHMENT_TYPES else None


def infer_attachment_type_from_mime(mime_type: str | None) -> str:
    if not mime_type:
        return "document"

    if mime_type.startswith("image/"):
        return "photo"

    if mime_type.startswith("video/"):
        return "video"

    if mime_type.startswith("audio/"):
        return "audio"

    return "document"


def infer_attachment_type_from_url(attachment_url: str | None) -> str:
    if not attachment_url:
        return "document"

    path = urlparse(attachment_url).path
    mime_type, _ = mimetypes.guess_type(path)
    return infer_attachment_type_from_mime(mime_type)


class TelegramBotManager:
    def __init__(
        self,
        bot_token: str,
        config_service,
    ) -> None:
        self.bot_token = bot_token
        self.config_service = config_service
        self.bot = telebot.TeleBot(bot_token)
        self.ready = False
        self._polling_thread: threading.Thread | None = None
        self._handlers_registered = False

    def _register_handlers(self) -> None:
        if self._handlers_registered:
            return

        @self.bot.message_handler(commands=["start"])
        def handle_start(message):
            try:
                start_message = self.config_service.get_start_message()
                self.bot.reply_to(message, start_message)
            except Exception as error:  # noqa: BLE001
                print("Gagal menjalankan command /start:", str(error))

        self._handlers_registered = True

    def start(self) -> None:
        if self._polling_thread is not None and self._polling_thread.is_alive():
            return

        try:
            self.bot.get_me()
            self._register_handlers()
        except Exception as error:  # noqa: BLE001
            self.ready = False
            print(
                "Gagal mengaktifkan Telegram bot. API tetap berjalan, tetapi fitur kirim pesan belum tersedia:",
                str(error),
            )
            return

        def run_polling() -> None:
            try:
                self.bot.infinity_polling(timeout=20, long_polling_timeout=20)
            except Exception as error:  # noqa: BLE001
                self.ready = False
                print("Polling bot terhenti:", str(error))

        self._polling_thread = threading.Thread(target=run_polling, daemon=True)
        self._polling_thread.start()
        self.ready = True
        print("Telegram bot polling sudah aktif.")

    def stop(self) -> None:
        self.ready = False

        try:
            self.bot.stop_polling()
        except Exception as error:  # noqa: BLE001
            print("Terjadi error saat shutdown bot:", str(error))

        if self._polling_thread is not None and self._polling_thread.is_alive():
            self._polling_thread.join(timeout=2)

    def send_message_payload(
        self,
        chat_id: str,
        message: str | None,
        attachment_file=None,
        attachment_url: str | None = None,
        attachment_type: str | None = None,
    ) -> dict:
        if not self.ready:
            raise BotNotReadyError("Telegram bot belum siap.")

        if not chat_id:
            raise ValueError("chatId wajib diisi.")

        if attachment_file is None and not attachment_url:
            if not message or not message.strip():
                raise ValueError("message wajib diisi jika tidak ada attachment.")

            response = self.bot.send_message(chat_id=chat_id, text=message)
            return {"type": "text", "response": response}

        selected_type = normalize_attachment_type(attachment_type)

        source = attachment_url
        if attachment_file is not None:
            raw_bytes = attachment_file.read()
            if not raw_bytes:
                raise ValueError("attachment file kosong.")

            stream = BytesIO(raw_bytes)
            stream.name = attachment_file.filename or "attachment"
            source = stream

            if not selected_type:
                selected_type = infer_attachment_type_from_mime(attachment_file.mimetype)

        if not selected_type:
            selected_type = infer_attachment_type_from_url(attachment_url)

        if selected_type == "photo":
            response = self.bot.send_photo(chat_id=chat_id, photo=source, caption=message)
        elif selected_type == "video":
            response = self.bot.send_video(chat_id=chat_id, video=source, caption=message)
        elif selected_type == "audio":
            response = self.bot.send_audio(chat_id=chat_id, audio=source, caption=message)
        elif selected_type == "voice":
            response = self.bot.send_voice(chat_id=chat_id, voice=source, caption=message)
        elif selected_type == "animation":
            response = self.bot.send_animation(
                chat_id=chat_id,
                animation=source,
                caption=message,
            )
        else:
            response = self.bot.send_document(
                chat_id=chat_id,
                document=source,
                caption=message,
            )

        return {"type": selected_type, "response": response}
