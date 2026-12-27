from fastapi import FastAPI
from database import engine, base
from routes import router

from contextlib import asynccontextmanager
from services.telegram import set_webhook,start_client,close_client



@asynccontextmanager
async def lifespan(app: FastAPI):
    await start_client()

    result = await set_webhook()

    print("Telegram webhook:", result)

    yield
    await close_client()

app=FastAPI(lifespan=lifespan)

base.metadata.create_all(bind=engine)

app.include_router(router)