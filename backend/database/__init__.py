"""
Module base de données : modèles, repositories et configuration SQLAlchemy.

Organisation:
- database.py : Configuration SQLAlchemy, session management, init DB
- models.py : Définitions SQLAlchemy des tables
- repositories.py : Repositories CRUD pour chaque modèle
- __init__.py : Exports centralisés
"""

# Imports de configuration
from backend.database.database import (
    Base,
    engine,
    SessionLocal,
    get_db,
    init_db,
    reset_index,
    drop_all,
    recreate_all,
)

# Imports des repositories
from backend.database.repositories import (
    DocumentRepository,
    DocumentChunkRepository,
    UserRepository,
    ConversationHistoryRepository,
    MessageRepository,
)

__all__ = [
    # Configuration
    "Base",
    "engine",
    "SessionLocal",
    "get_db",
    "init_db",
    "reset_index",
    "drop_all",
    "recreate_all",
    # Repositories
    "DocumentRepository",
    "DocumentChunkRepository",
    "UserRepository",
    "ConversationHistoryRepository",
    "MessageRepository",
]
