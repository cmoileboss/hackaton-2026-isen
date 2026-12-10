"""
Routes d'appel à la mise à jour/création de la base de données.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.chunk import process_all_documents
from backend.database import repositories as repo
from backend.database.database import get_db
from backend.logger import logger

router = APIRouter(prefix="/database", tags=["database"])

@router.post("/chunk-all")
def ask():
    """Fais le chunking des documents dans la base de données."""
    logger.info("Début du traitement de tous les documents (chunking)")
    try:
        process_all_documents()
        logger.info("Traitement des documents terminé avec succès")
        return {"result": "OK"}
    except Exception as e:
        logger.error(f"Erreur lors du traitement des documents: {str(e)}")
        raise

# ============================================================ Document routes
@router.get("/document/get-all")
def get_all_documents(db: Session = Depends(get_db)):
    """Renvoie tous les documents de la base de données."""
    document_repo = repo.DocumentRepository(db)
    result = document_repo.get_all()
    return {"result": result}

@router.get("/document/get-by-id/{id}")
def get_document_by_id(id: int, db: Session = Depends(get_db)):
    """Renvoie un document par son ID."""
    document_repo = repo.DocumentRepository(db)
    result = document_repo.get_by_id(id)
    if not result:
        raise HTTPException(status_code=404, detail="Document non trouvé")
    return {"result": result}

# ============================================================ DocumentChunk routes
@router.get("/document-chunk/get-all")
def get_all_document_chunks(db: Session = Depends(get_db)):
    """Renvoie tous les chunks de documents de la base de données."""
    chunk_repo = repo.DocumentChunkRepository(db)
    result = chunk_repo.get_all()
    return {"result": result}

@router.get("/document-chunk/get-by-id/{id}")
def get_document_chunk_by_id(id: int, db: Session = Depends(get_db)):
    """Renvoie un chunk de document par son ID."""
    chunk_repo = repo.DocumentChunkRepository(db)
    result = chunk_repo.get_by_id(id)
    if not result:
        raise HTTPException(status_code=404, detail="DocumentChunk non trouvé")
    return {"result": result}

# ============================================================ User routes
@router.get("/user/get-all")
def get_all_users(db: Session = Depends(get_db)):
    """Renvoie tous les utilisateurs de la base de données."""
    user_repo = repo.UserRepository(db)
    result = user_repo.get_all()
    return {"result": result}

@router.get("/user/get-by-id/{id}")
def get_user_by_id(id: int, db: Session = Depends(get_db)):
    """Renvoie un utilisateur par son ID."""
    user_repo = repo.UserRepository(db)
    result = user_repo.get_by_id(id)
    if not result:
        raise HTTPException(status_code=404, detail="User non trouvé")
    return {"result": result}

# ============================================================ ConversationHistory routes
@router.get("/conversation-history/get-all")
def get_all_conversations(db: Session = Depends(get_db)):
    """Renvoie toutes les conversations de la base de données."""
    conversation_repo = repo.ConversationHistoryRepository(db)
    result = conversation_repo.get_all()
    return {"result": result}

@router.get("/conversation-history/get-by-id/{id}")
def get_conversation_by_id(id: int, db: Session = Depends(get_db)):
    """Renvoie une conversation par son ID."""
    conversation_repo = repo.ConversationHistoryRepository(db)
    result = conversation_repo.get_by_id(id)
    if not result:
        raise HTTPException(status_code=404, detail="Conversation non trouvée")
    return {"result": result}

# ============================================================ Message routes
@router.get("/message/get-all")
def get_all_messages(db: Session = Depends(get_db)):
    """Renvoie tous les messages de la base de données."""
    message_repo = repo.MessageRepository(db)
    result = message_repo.get_all()
    return {"result": result}

@router.get("/message/get-by-id/{id}")
def get_message_by_id(id: int, db: Session = Depends(get_db)):
    """Renvoie un message par son ID."""
    message_repo = repo.MessageRepository(db)
    result = message_repo.get_by_id(id)
    if not result:
        raise HTTPException(status_code=404, detail="Message non trouvé")
    return {"result": result}
