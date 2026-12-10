from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.routes import refresh_index, router
from core.seed import seed_if_needed
from database import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    seed_if_needed()
    refresh_index()
    yield


app = FastAPI(title="DocuMind RAG", version="1.0.0", lifespan=lifespan)
app.include_router(router)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
def root():
    return FileResponse("static/index.html")
