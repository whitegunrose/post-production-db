"""Start the website:  python app.py   (or double-click run.command / run.bat)"""
import sys
import threading
import webbrowser

from app.db import load_config
from app.main import app

if __name__ == "__main__":
    try:
        port = load_config()["app_port"]
    except FileNotFoundError as e:
        print(e)
        sys.exit(1)
    url = f"http://127.0.0.1:{port}"
    print(f"\n  Post Production DB is running at {url}\n  Press Ctrl+C to stop.\n")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    # threaded=True lets two browser tabs run transactions at the same time
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
