import json
from pathlib import Path


class BotConfigService:
    def __init__(self, config_path: str | None = None, default_start_message: str | None = None) -> None:
        self.config_path = Path(config_path or "data/bot-config.json")
        self.default_start_message = (
            default_start_message or "Halo, selamat datang! Silakan kirim pesan Anda."
        )
        self._cache: dict | None = None

    def ensure_directory(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict:
        if self._cache is not None:
            return self._cache

        self.ensure_directory()

        if self.config_path.exists():
            raw = self.config_path.read_text(encoding="utf-8")
            self._cache = json.loads(raw)
        else:
            self._cache = {"startMessage": self.default_start_message}
            self.save(self._cache)

        return self._cache

    def save(self, config: dict) -> None:
        self.ensure_directory()
        self._cache = config
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    def get_start_message(self) -> str:
        config = self.load()
        return config.get("startMessage") or self.default_start_message

    def set_start_message(self, message: str) -> str:
        if not message or not message.strip():
            raise ValueError("Start message tidak boleh kosong.")

        config = self.load()
        config["startMessage"] = message.strip()
        self.save(config)
        return config["startMessage"]
