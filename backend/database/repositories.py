"""
Repositories CRUD pour les modèles SQLAlchemy.

Chaque repository encapsule la logique d'accès aux données pour un modèle.
"""

from datetime import date, datetime
from typing import Generic, List, Optional, TypeVar

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.database.models import Document, DocumentChunk, User, ConversationHistory, Message

# Import pour la recherche vectorielle
from pgvector.sqlalchemy import Vector

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """Repository générique pour les opérations CRUD de base."""

    def __init__(self, session: Session, model_class: type[T]):
        self.session = session
        self.model_class = model_class

    def create(self, **kwargs) -> T:
        """Créer une nouvelle instance."""
        instance = self.model_class(**kwargs)
        self.session.add(instance)
        self.session.commit()
        self.session.refresh(instance)
        return instance

    def get_by_id(self, id: int) -> Optional[T]:
        """Récupérer par ID."""
        return self.session.query(self.model_class).filter(self.model_class.id == id).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        """Récupérer tous les enregistrements avec pagination."""
        return (
            self.session.query(self.model_class)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def update(self, id: int, **kwargs) -> Optional[T]:
        """Mettre à jour un enregistrement."""
        instance = self.get_by_id(id)
        if not instance:
            return None
        for key, value in kwargs.items():
            setattr(instance, key, value)
        self.session.commit()
        self.session.refresh(instance)
        return instance

    def delete(self, id: int) -> bool:
        """Supprimer un enregistrement."""
        instance = self.get_by_id(id)
        if not instance:
            return False
        self.session.delete(instance)
        self.session.commit()
        return True

    def count(self) -> int:
        """Compter le nombre total d'enregistrements."""
        return self.session.query(self.model_class).count()


# ============================================================ DocumentRepository
class DocumentRepository(BaseRepository[Document]):
    """Repository pour le modèle Document."""

    def __init__(self, session: Session):
        super().__init__(session, Document)

    def get_by_filename(self, filename: str) -> Optional[Document]:
        """Récupérer un document par son nom de fichier."""
        return self.session.query(Document).filter(Document.filename == filename).first()

    def get_by_file_hash(self, file_hash: str) -> Optional[Document]:
        """Récupérer un document par son hash SHA-256."""
        return self.session.query(Document).filter(Document.file_hash == file_hash).first()

    def get_by_reference(self, reference_code: str, revision: Optional[str] = None) -> List[Document]:
        """Récupérer des documents par code de référence et optionnellement révision."""
        query = self.session.query(Document).filter(Document.reference_code == reference_code)
        if revision:
            query = query.filter(Document.revision == revision)
        return query.all()

    def get_by_vehicle(self, vehicle: str, skip: int = 0, limit: int = 100) -> List[Document]:
        """Récupérer les documents par véhicule."""
        return (
            self.session.query(Document)
            .filter(Document.vehicle == vehicle)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_circuit(self, circuit: str, skip: int = 0, limit: int = 100) -> List[Document]:
        """Récupérer les documents par circuit."""
        return (
            self.session.query(Document)
            .filter(Document.circuit == circuit)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def search_by_reference_code(self, pattern: str) -> List[Document]:
        """Rechercher des documents par pattern de code de référence."""
        return (
            self.session.query(Document)
            .filter(Document.reference_code.ilike(f"%{pattern}%"))
            .all()
        )

    def get_recent(self, limit: int = 10) -> List[Document]:
        """Récupérer les documents les plus récents."""
        return (
            self.session.query(Document)
            .order_by(desc(Document.created_at))
            .limit(limit)
            .all()
        )

    def get_by_date_range(self, start_date: date, end_date: date) -> List[Document]:
        """Récupérer les documents dans une plage de dates."""
        return (
            self.session.query(Document)
            .filter(Document.document_date >= start_date)
            .filter(Document.document_date <= end_date)
            .all()
        )


# ============================================================ DocumentChunkRepository
class DocumentChunkRepository(BaseRepository[DocumentChunk]):
    """Repository pour le modèle DocumentChunk."""

    def __init__(self, session: Session):
        super().__init__(session, DocumentChunk)

    def get_by_document_id(self, document_id: int, skip: int = 0, limit: int = 100) -> List[DocumentChunk]:
        """Récupérer tous les chunks d'un document."""
        return (
            self.session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_document_and_index(self, document_id: int, chunk_index: int) -> Optional[DocumentChunk]:
        """Récupérer un chunk spécifique par document et index."""
        return (
            self.session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .filter(DocumentChunk.chunk_index == chunk_index)
            .first()
        )

    def get_chunks_with_embedding(self, document_id: int) -> List[DocumentChunk]:
        """Récupérer les chunks d'un document qui ont un embedding."""
        return (
            self.session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .filter(DocumentChunk.embedding.isnot(None))
            .order_by(DocumentChunk.chunk_index)
            .all()
        )

    def count_by_document(self, document_id: int) -> int:
        """Compter le nombre de chunks pour un document."""
        return (
            self.session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .count()
        )

    def delete_by_document_id(self, document_id: int) -> int:
        """Supprimer tous les chunks d'un document."""
        count = self.session.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
        self.session.commit()
        return count

    def bulk_create(self, chunks_data: List[dict]) -> List[DocumentChunk]:
        """Créer plusieurs chunks en une seule opération."""
        chunks = [DocumentChunk(**data) for data in chunks_data]
        self.session.add_all(chunks)
        self.session.commit()
        return chunks

    def search_similar(self, query_embedding: List[float], limit: int = 5) -> List[DocumentChunk]:
        """Rechercher les chunks les plus similaires à un vecteur de requête.
        
        Utilise la distance cosinus pour trouver les chunks les plus proches.
        
        Args:
            query_embedding: Le vecteur d'embedding de la requête
            limit: Nombre maximum de résultats à retourner
            
        Returns:
            Liste des chunks les plus similaires, triés par pertinence
        """
        # Utilise l'opérateur <=> de pgvector pour la distance cosinus
        return (
            self.session.query(DocumentChunk)
            .filter(DocumentChunk.embedding.isnot(None))
            .order_by(DocumentChunk.embedding.cosine_distance(query_embedding))
            .limit(limit)
            .all()
        )


# ============================================================ UserRepository
class UserRepository(BaseRepository[User]):
    """Repository pour le modèle User."""

    def __init__(self, session: Session):
        super().__init__(session, User)

    def get_by_username(self, username: str) -> Optional[User]:
        """Récupérer un utilisateur par son nom d'utilisateur."""
        return self.session.query(User).filter(User.username == username).first()

    def get_by_role(self, role: str, skip: int = 0, limit: int = 100) -> List[User]:
        """Récupérer les utilisateurs par rôle."""
        return (
            self.session.query(User)
            .filter(User.role == role)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def exists_username(self, username: str) -> bool:
        """Vérifier si un nom d'utilisateur existe."""
        return self.session.query(User).filter(User.username == username).first() is not None

    def search_by_username(self, pattern: str) -> List[User]:
        """Rechercher des utilisateurs par pattern de nom."""
        return (
            self.session.query(User)
            .filter(User.username.ilike(f"%{pattern}%"))
            .all()
        )

    def update_password(self, user_id: int, password_hash: str) -> Optional[User]:
        """Mettre à jour le mot de passe d'un utilisateur."""
        return self.update(user_id, password_hash=password_hash)

    def update_role(self, user_id: int, role: str) -> Optional[User]:
        """Mettre à jour le rôle d'un utilisateur."""
        return self.update(user_id, role=role)


# ============================================================ ConversationHistoryRepository
class ConversationHistoryRepository(BaseRepository[ConversationHistory]):
    """Repository pour le modèle ConversationHistory."""

    def __init__(self, session: Session):
        super().__init__(session, ConversationHistory)

    def get_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> List[ConversationHistory]:
        """Récupérer toutes les conversations d'un utilisateur."""
        return (
            self.session.query(ConversationHistory)
            .filter(ConversationHistory.user_id == user_id)
            .order_by(desc(ConversationHistory.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_recent_conversations(self, limit: int = 10) -> List[ConversationHistory]:
        """Récupérer les conversations les plus récentes."""
        return (
            self.session.query(ConversationHistory)
            .order_by(desc(ConversationHistory.created_at))
            .limit(limit)
            .all()
        )

    def get_conversations_by_date_range(self, start_date: datetime, end_date: datetime) -> List[ConversationHistory]:
        """Récupérer les conversations dans une plage de dates."""
        return (
            self.session.query(ConversationHistory)
            .filter(ConversationHistory.created_at >= start_date)
            .filter(ConversationHistory.created_at <= end_date)
            .all()
        )

    def search_by_title(self, pattern: str) -> List[ConversationHistory]:
        """Rechercher des conversations par titre."""
        return (
            self.session.query(ConversationHistory)
            .filter(ConversationHistory.title.ilike(f"%{pattern}%"))
            .all()
        )

    def count_by_user(self, user_id: int) -> int:
        """Compter le nombre de conversations d'un utilisateur."""
        return (
            self.session.query(ConversationHistory)
            .filter(ConversationHistory.user_id == user_id)
            .count()
        )


# ============================================================ MessageRepository
class MessageRepository(BaseRepository[Message]):
    """Repository pour le modèle Message."""

    def __init__(self, session: Session):
        super().__init__(session, Message)

    def get_by_conversation_id(self, conversation_id: int, skip: int = 0, limit: int = 100) -> List[Message]:
        """Récupérer tous les messages d'une conversation."""
        return (
            self.session.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_conversation_and_role(self, conversation_id: int, role: str) -> List[Message]:
        """Récupérer les messages d'une conversation par rôle."""
        return (
            self.session.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .filter(Message.role == role)
            .order_by(Message.created_at)
            .all()
        )

    def count_by_conversation(self, conversation_id: int) -> int:
        """Compter le nombre de messages dans une conversation."""
        return (
            self.session.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .count()
        )

    def get_latest_message(self, conversation_id: int) -> Optional[Message]:
        """Récupérer le dernier message d'une conversation."""
        return (
            self.session.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(desc(Message.created_at))
            .first()
        )

    def get_messages_by_date_range(self, conversation_id: int, start_date: datetime, end_date: datetime) -> List[Message]:
        """Récupérer les messages d'une conversation dans une plage de dates."""
        return (
            self.session.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .filter(Message.created_at >= start_date)
            .filter(Message.created_at <= end_date)
            .order_by(Message.created_at)
            .all()
        )

    def bulk_create(self, messages_data: List[dict]) -> List[Message]:
        """Créer plusieurs messages en une seule opération."""
        messages = [Message(**data) for data in messages_data]
        self.session.add_all(messages)
        self.session.commit()
        return messages

    def delete_by_conversation_id(self, conversation_id: int) -> int:
        """Supprimer tous les messages d'une conversation."""
        count = self.session.query(Message).filter(Message.conversation_id == conversation_id).delete()
        self.session.commit()
        return count
