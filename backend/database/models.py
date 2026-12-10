"""
Modèles SQLAlchemy 2.x — schéma RAG Écurie Calanques Racing.

Tables : documents, document_chunks, users, conversation_history, messages.

Écarts volontaires par rapport au script SQL d'origine (corrections) :
- pas d'index IVFFlat sur les embeddings : quelques milliers de chunks, la recherche
  exacte est rapide et ne rate rien ; un IVFFlat créé sur table vide est inutilisable ;
- conversation_history : ajout de created_at (les index du script y faisaient référence),
  suppression des index sur session_id / query_text (colonnes inexistantes) ;
- messages : ON DELETE CASCADE vers la conversation, rôle limité à 'user' / 'assistant' ;
- index redondants retirés (UNIQUE sur filename et username crée déjà un index).
"""

import os
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.database import Base

EMBED_DIM = int(os.getenv("EMBED_DIM", "1024"))  # bge-m3 = 1024


# ============================================================ documents
class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Identification du fichier
    filename: Mapped[str] = mapped_column(String(255), unique=True)
    filepath: Mapped[str] = mapped_column(String(500))
    format: Mapped[str] = mapped_column(String(10))  # 'md', 'html', 'pdf', 'png'

    # Métadonnées extraites
    reference_code: Mapped[str | None] = mapped_column(String(50))  # ex. SPEC-V8T-002, TSB-014
    revision: Mapped[str | None] = mapped_column(String(10))        # A, B, C...
    document_date: Mapped[date | None] = mapped_column(Date)

    # Classification
    vehicle: Mapped[str | None] = mapped_column(String(50))   # 'Mistral M26', 'Sirocco S25', 'Libeccio L24', 'Toutes'
    circuit: Mapped[str | None] = mapped_column(String(100))  # 'Calanques', 'Mont-Faron', 'Rade', 'Sainte-Baume'

    # Contenu
    raw_content: Mapped[str | None] = mapped_column(Text)        # contenu brut extrait
    processed_content: Mapped[str | None] = mapped_column(Text)  # contenu nettoyé

    # Signature du fichier (hash SHA-256)
    file_hash: Mapped[str | None] = mapped_column(String(64))    # empreinte SHA-256 du fichier

    # Horodatage
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="DocumentChunk.chunk_index",
    )

    __table_args__ = (
        CheckConstraint("format IN ('md', 'html', 'pdf', 'png')", name="ck_documents_format"),
        Index("idx_documents_vehicle", "vehicle"),
        Index("idx_documents_reference", "reference_code", "revision"),
    )

    def __repr__(self) -> str:
        return f"<Document {self.filename} ref={self.reference_code} rev={self.revision}>"


# ============================================================ document_chunks
class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))

    chunk_index: Mapped[int] = mapped_column(Integer)  # 0, 1, 2...
    title: Mapped[str | None] = mapped_column(String(500))  # titre de la section
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBED_DIM))

    document: Mapped[Document] = relationship(back_populates="chunks")

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_chunks_document_index"),
        Index("idx_chunks_document", "document_id"),
    )

    def __repr__(self) -> str:
        return f"<DocumentChunk doc={self.document_id} #{self.chunk_index}>"


# ============================================================ users
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))  # bcrypt ou argon2, jamais le mot de passe
    role: Mapped[str] = mapped_column(String(50), default="engineer", server_default="engineer")

    conversations: Mapped[list["ConversationHistory"]] = relationship(back_populates="user")

    __table_args__ = (
        CheckConstraint("role IN ('engineer', 'mechanic', 'manager', 'admin')", name="ck_users_role"),
    )

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.role})>"


# ============================================================ conversation_history
class ConversationHistory(Base):
    __tablename__ = "conversation_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(100))  # nom de la session
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped[User | None] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Message.created_at",
    )

    __table_args__ = (
        Index("idx_history_user", "user_id"),
        Index("idx_history_date", created_at.desc()),
    )

    def __repr__(self) -> str:
        return f"<ConversationHistory {self.id} {self.title!r}>"


# ============================================================ messages
class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversation_history.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(20))  # 'user' ou 'assistant'
    text_message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    conversation: Mapped[ConversationHistory] = relationship(back_populates="messages")

    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="ck_messages_role"),
        Index("idx_messages_conversation", "conversation_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Message {self.role} conv={self.conversation_id}>"