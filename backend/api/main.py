"""
PID — Plataforma Interativa de Descarbonização
API FastAPI — ponto de entrada principal
"""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import infraestrutura, kpis, biocombustiveis, industria, pid, hidrogenio, emissoes
from .services import data_loader

load_dotenv(Path(__file__).parent / ".env")

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "info").upper(),
    format="%(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Inicializando cache de dados…")
    data_loader.initialize()
    logger.info("API pronta.")
    yield
    logger.info("Encerrando API.")


app = FastAPI(
    title="PID — Plataforma Interativa de Descarbonização",
    description="API de dados geoespaciais de energia renovável e descarbonização industrial do Brasil.",
    version="0.1.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000")
origins = [o.strip() for o in raw_origins.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(infraestrutura.router)
app.include_router(kpis.router)
app.include_router(biocombustiveis.router)
app.include_router(industria.router)
app.include_router(pid.router)
app.include_router(hidrogenio.router)
app.include_router(emissoes.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/", tags=["health"])
async def root():
    return {"status": "ok", "version": "0.1.0", "docs": "/docs"}
