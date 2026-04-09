# Telegram Bot API (Python + Flask)

Versi Python dari project Telegram Bot API dengan fitur:
- Telegram bot command `/start`
- REST API kirim pesan teks
- REST API kirim attachment (upload file atau URL)
- Konfigurasi start message via API
- HTTP server menggunakan Flask
- Support Docker

## Struktur Project

```bash
telegram-bot-api-python/
├── main.py
├── src/
│   ├── __init__.py
│   ├── config_service.py
│   ├── main.py
│   └── telegram_service.py
├── data/
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 1. Setup Lokal

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Isi `.env`:

```env
BOT_TOKEN=isi_token_bot_telegram_anda
PORT=3000
START_MESSAGE=Halo, selamat datang! Silakan kirim pesan Anda.
API_KEY=
BOT_CONFIG_PATH=data/bot-config.json
```

Jalankan:

```bash
python main.py
```

Untuk mode auto-reload saat development:

```bash
RELOAD=true python main.py
```

Catatan: mode reload Flask akan menjalankan proses reloader tambahan selama development.

## 2. Setup Docker

```bash
cp .env.example .env
# isi BOT_TOKEN di .env
docker compose up -d --build
```

## 3. Endpoint REST API

Base URL: `http://localhost:3000/api`

Jika `API_KEY` diisi, tambahkan header:

```http
x-api-key: isi_api_key_anda
```

Kecuali endpoint `GET /health`, endpoint API lain tetap memerlukan `x-api-key` saat `API_KEY` diisi.

### Health Check

```http
GET /health
```

### Kirim Pesan Text

```http
POST /messages/send
Content-Type: application/json
```

```json
{
  "chatId": "123456789",
  "message": "Halo dari REST API"
}
```

### Kirim Attachment Upload

Gunakan `multipart/form-data`:
- `chatId` (wajib)
- `message` (opsional)
- `attachmentType` (`photo|video|audio|voice|animation|document`, opsional)
- `attachment` (file, wajib jika tidak pakai `attachmentUrl`)

### Kirim Attachment via URL

```http
POST /messages/send
Content-Type: application/json
```

```json
{
  "chatId": "123456789",
  "message": "Lihat gambar ini",
  "attachmentType": "photo",
  "attachmentUrl": "https://example.com/image.jpg"
}
```

### Ambil Start Message

```http
GET /config/start-message
```

### Ubah Start Message

```http
PUT /config/start-message
Content-Type: application/json
```

```json
{
  "message": "Halo! Selamat datang di bot kami."
}
```

## Catatan

- API tetap berjalan di port 3000 walaupun bot Telegram gagal inisialisasi.
- Jika bot belum siap, endpoint `/messages/send` akan mengembalikan HTTP 503.
- User harus pernah chat bot dulu agar bot bisa kirim pesan ke user tersebut.
