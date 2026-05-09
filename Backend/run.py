"""
Entry point for running the server with:
    python run.py
or:
    uvicorn app.main:app --reload
"""

import uvicorn

from app.core.config import settings
from app.main import create_app

app = create_app()

if __name__ == "__main__":
    print("\n🚀 SERVER IS STARTING ON PORT 8002...")
    print("👉 If you don't see 'Application startup complete' below, the server has crashed.\n")
    uvicorn.run(
        "run:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
