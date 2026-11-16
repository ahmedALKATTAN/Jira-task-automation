"""Start the API and open Swagger in the browser: python -m app"""

import threading
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT = 8000
SWAGGER_URL = f"http://{HOST}:{PORT}/docs"


def open_swagger() -> None:
    webbrowser.open(SWAGGER_URL)


if __name__ == "__main__":
    # Give the server a moment to start, then open the browser once.
    threading.Timer(1.5, open_swagger).start()
    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=True)
