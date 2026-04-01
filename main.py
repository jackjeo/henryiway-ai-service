from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from api import chat, questionnaire, regulation, report, embed
from db.redis import redis_client
from db.postgres import postgres_db
from db.qdrant import qdrant_db
from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    await redis_client.connect()
    await postgres_db.connect()
    qdrant_db.connect()
    yield
    await redis_client.disconnect()
    await postgres_db.disconnect()
    qdrant_db.disconnect()


app = FastAPI(
    title="HenryIway AI Service",
    description="企业合规管理 SaaS - AI 服务",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(questionnaire.router)
app.include_router(regulation.router)
app.include_router(report.router)
app.include_router(embed.router)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "henryiway-ai",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    return {
        "message": "HenryIway AI Service",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
