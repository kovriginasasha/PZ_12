from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from database.connection import conn
from routes.auth import auth_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()  # при запуске создаём БД и таблицу пользователей
    yield


app = FastAPI(title="FitLife: сервис регистрации и входа", lifespan=lifespan)

# CORS: разрешаем странице интерфейса обращаться к этому сервису
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/auth")


@app.get("/", include_in_schema=False)
async def home():
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8003, reload=True)
