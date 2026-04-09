import atexit
import os
import signal

from src.main import app, start_services, stop_services


def main() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "3000"))
    reload_enabled = os.getenv("RELOAD", "false").lower() == "true"

    should_start_services = not reload_enabled or os.getenv("WERKZEUG_RUN_MAIN") == "true"

    if should_start_services:
        start_services()
        atexit.register(stop_services)

    def handle_shutdown(signum, frame):  # noqa: ARG001
        stop_services()
        raise SystemExit(0)

    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    app.run(
        host=host,
        port=port,
        debug=reload_enabled,
        use_reloader=reload_enabled,
    )


if __name__ == "__main__":
    main()
