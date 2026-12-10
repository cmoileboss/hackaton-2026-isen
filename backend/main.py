"""
Point d'entrée de l'API.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import time

from backend.api.endpoints import llm_endpoints, database_endpoints
from backend.logger import logger


app = FastAPI(
    title="RAG Hackathon",
    description="API exposant le pipeline RAG.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(llm_endpoints.router)
app.include_router(database_endpoints.router)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware pour logger toutes les requêtes HTTP."""
    start_time = time.time()
    
    # Logger la requête entrante
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Client: {request.client.host if request.client else 'unknown'}"
    )
    
    # Traiter la requête
    response = await call_next(request)
    
    # Calculer la durée
    process_time = time.time() - start_time
    
    # Logger la réponse
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Durée: {process_time:.3f}s"
    )
    
    return response


@app.on_event("startup")
async def startup_event():
    """Log au démarrage de l'application."""
    logger.info("=" * 60)
    logger.info("Démarrage de l'API RAG Hackathon")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Log à l'arrêt de l'application."""
    logger.info("=" * 60)
    logger.info("Arrêt de l'API RAG Hackathon")
    logger.info("=" * 60)