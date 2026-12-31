"""FRIDAY launcher."""
import uvicorn
from core import HOST, PORT, PIN
from web import app


if __name__ == "__main__":
    print(f"\nOpen http://localhost:{PORT}   PIN: {PIN}\n")
    uvicorn.run(app, host=HOST, port=PORT)
