import logging

from fastapi import FastAPI

from app.api import videos

logging.basicConfig(level=logging.INFO, format="%(message)s")

app = FastAPI(title="VidMentor API")
app.include_router(videos.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}