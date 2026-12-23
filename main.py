import argparse
import os
import sys
import webbrowser
from threading import Timer
from notes.app import create_app


def open_browser(port: int) -> None:
    webbrowser.open_new(f"http://127.0.0.1:{port}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch the Clean Notes application.")
    parser.add_argument("--port", type=int, default=5000, help="Port to run server on (default: 5000)")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host IP (default: 127.0.0.1)")
    parser.add_argument("--db", type=str, default="notes.db", help="Path to SQLite database file")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    args = parser.parse_args()

    app = create_app(db_path=args.db)

    if not args.no_browser and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        Timer(1.0, open_browser, args=(args.port,)).start()

    print(f"\n  ✦ Clean Notes App is running at: http://{args.host}:{args.port}/")
    print("  ✦ Press Ctrl+C to stop.\n")
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
