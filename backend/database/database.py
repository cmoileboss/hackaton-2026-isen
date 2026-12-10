"""
Configuration SQLAlchemy 2.x pour la base de données PostgreSQL avec pgvector.

Gère :
- Connexion à PostgreSQL avec URL dynamique
- Session management (get_db, context manager)
- Initialisation des tables (create_all, reset_index)
- Extension pgvector pour les embeddings vectoriels
"""

import os
import sys
from pathlib import Path
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Charger les variables d'environnement
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# Configuration de la base de données
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://user:password@localhost/hackaton"
)

# Créer le moteur SQLAlchemy
engine = create_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "False").lower() == "true",
    pool_pre_ping=True,  # Vérifier la connexion avant chaque requête
    pool_size=10,
    max_overflow=20,
)

# Session factory
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Classe de base de tous les modèles SQLAlchemy.
    
    Tous les modèles doivent hériter de cette classe pour être
    enregistrés dans Base.metadata.
    """
    pass


def get_db() -> Generator[Session, None, None]:
    """Dépendance FastAPI pour obtenir une session avec context manager.
    
    Yields:
        Session: Session fermée automatiquement après utilisation.
        
    Usage (FastAPI):
        @app.get("/documents")
        async def list_documents(session = Depends(get_db)):
            repo = DocumentRepository(session)
            return repo.get_all()
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


# Événement : afficher les événements de pool de connexion si SQL_DEBUG=True
if os.getenv("SQL_DEBUG", "False").lower() == "true":
    @event.listens_for(Engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        """Callback quand une connexion est établie."""
        print(f"[DB] Connexion établie: {dbapi_conn}")

    @event.listens_for(Engine, "close")
    def receive_close(dbapi_conn, connection_record):
        """Callback quand une connexion est fermée."""
        print(f"[DB] Connexion fermée: {dbapi_conn}")


def init_db() -> None:
    """Initialise la base de données.
    
    1. Active l'extension pgvector (pour les embeddings vectoriels)
    2. Crée toutes les tables manquantes (en fonction de Base.metadata)
    
    Idempotent : exécutable plusieurs fois sans erreur.
    
    Usage:
        from backend.database import init_db
        init_db()
    """
    # Importer les modèles pour les enregistrer dans Base.metadata
    from backend.database.models import (
        Document, DocumentChunk, User, ConversationHistory, Message
    )

    with engine.begin() as conn:
        # Créer l'extension pgvector (idempotent)
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        print("[DB] Extension pgvector activée")
    
    # Créer les tables manquantes
    Base.metadata.create_all(engine)
    print("[DB] Tables créées")


def reset_index() -> None:
    """Réinitialise l'index des documents et chunks.
    
    Supprime et recrée UNIQUEMENT les tables :
    - documents
    - document_chunks
    
    Les tables users et conversation_history sont préservées.
    
    Usage (attention !):
        from backend.database import reset_index
        reset_index()  # Perte des données de documents/chunks
    """
    from backend.database.models import Document, DocumentChunk
    
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    
    # Tables à réinitialiser (en ordre inverse de création pour les FK)
    tables_to_reset = [
        DocumentChunk.__table__,  # Dépend de Document
        Document.__table__,
    ]
    
    # Supprimer
    Base.metadata.drop_all(engine, tables=tables_to_reset)
    print("[DB] Tables supprimées: documents, document_chunks")
    
    # Recréer
    Base.metadata.create_all(engine, tables=list(reversed(tables_to_reset)))
    print("[DB] Tables recreées: documents, document_chunks")


def drop_all() -> None:
    """Supprime TOUTES les tables (attention !).
    
    Usage (DANGER):
        from backend.database import drop_all
        drop_all()  # Perte totale des données
    """
    Base.metadata.drop_all(engine)
    print("[DB] ⚠️ TOUTES les tables ont été supprimées")


def recreate_all() -> None:
    """Supprime et recrée TOUTES les tables (réinitialisation complète).
    
    Usage (DANGER):
        from backend.database import recreate_all
        recreate_all()  # Perte totale des données
    """
    drop_all()
    init_db()
    print("[DB] ✓ Base de données entièrement réinitialisée")


if __name__ == "__main__":
    # Test de connexion
    print("🔧 Configuration SQLAlchemy")
    print(f"  DATABASE_URL: {engine.url.render_as_string(hide_password=True)}")
    print(f"  Pool size: 10")
    print(f"  Max overflow: 20")
    
    # Tester la session
    session = get_db()
    print(f"  Session: {session}")
    session.close()
    print("✓ Session créée et fermée avec succès")
