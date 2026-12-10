"""
Routes d'appel à la mise à jour/création de la base de données.
"""

import threading
from dataclasses import dataclass

import bm25s
import Stemmer
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.schemas import QuestionRequest
from backend.llm import ask_llm, LLMError, LLMTimeoutError, LLMQuotaExceededError
from backend.database.database import get_db
from backend.database.repositories import DocumentChunkRepository
from backend.database.models import Document, DocumentChunk
from backend.logger import logger
from sentence_transformers import SentenceTransformer

router = APIRouter(prefix="/llm", tags=["llm"])

# Charger le modèle d'embedding (même modèle que pour les chunks)
MODEL_NAME = "BAAI/bge-m3"
embedding_model = SentenceTransformer(MODEL_NAME)


# ---------------------------------------------------------------------------
# AJOUT : recherche lexicale BM25 (bm25s) + fusion hybride
# ---------------------------------------------------------------------------

# Mots vides et racinisation en français (« configurer » ≈ « configuration »)
BM25_STOPWORDS = "fr"
bm25_stemmer = Stemmer.Stemmer("french")
# Constante standard de la Reciprocal Rank Fusion
RRF_K = 60


@dataclass
class LexicalChunk:
    """Copie légère d'un chunk, indépendante de la session SQLAlchemy."""
    document_id: int
    chunk_index: int
    content: str


# Index BM25 gardé en mémoire et construit à la première requête.
_bm25_retriever = None
_bm25_chunks: list = []
_bm25_corpus_size = -1
_bm25_lock = threading.Lock()


def _tokenize(texts: list):
    return bm25s.tokenize(
        texts,
        stopwords=BM25_STOPWORDS,
        stemmer=bm25_stemmer,
        show_progress=False,
    )


def invalidate_bm25_index() -> None:
    """Force la reconstruction de l'index BM25 à la prochaine requête.

    À appeler après une ingestion qui modifie le contenu de chunks
    existants (les ajouts et suppressions sont détectés automatiquement).
    """
    global _bm25_corpus_size
    with _bm25_lock:
        _bm25_corpus_size = -1


def _get_bm25_index(db: Session):
    """Retourne l'index BM25, en le (re)construisant si le nombre de chunks a changé."""
    global _bm25_retriever, _bm25_chunks, _bm25_corpus_size

    current_size = db.query(DocumentChunk).count()

    with _bm25_lock:
        if _bm25_retriever is None or current_size != _bm25_corpus_size:
            rows = db.query(
                DocumentChunk.document_id,
                DocumentChunk.chunk_index,
                DocumentChunk.content,
            ).all()
            chunks = [
                LexicalChunk(document_id=r.document_id, chunk_index=r.chunk_index, content=r.content or "")
                for r in rows
            ]

            retriever = None
            if chunks:
                retriever = bm25s.BM25()
                retriever.index(_tokenize([c.content for c in chunks]), show_progress=False)

            _bm25_retriever = retriever
            _bm25_chunks = chunks
            _bm25_corpus_size = current_size
            logger.info("Index BM25 construit sur %d chunks", len(chunks))

        return _bm25_retriever, _bm25_chunks


def search_lexical(db: Session, question: str, limit: int = 5) -> list:
    """Recherche lexicale BM25 sur le contenu des chunks.

    Retourne au plus `limit` chunks contenant au moins un mot significatif
    de la question, classés par score BM25 décroissant.
    """
    retriever, chunks = _get_bm25_index(db)
    if retriever is None:
        return []

    # Tokens de la question, limités à ceux connus de l'index
    query_tokens = bm25s.tokenize(
        [question],
        stopwords=BM25_STOPWORDS,
        stemmer=bm25_stemmer,
        return_ids=False,
        show_progress=False,
    )[0]
    query_tokens = [t for t in query_tokens if t in retriever.vocab_dict]
    if not query_tokens:
        return []

    k = min(limit, len(chunks))
    indices, scores = retriever.retrieve([query_tokens], k=k, show_progress=False)

    return [
        chunks[idx]
        for idx, score in zip(indices[0], scores[0])
        if score > 0
    ]


def reciprocal_rank_fusion(result_lists: list, limit: int = 5, k: int = RRF_K) -> list:
    """Fusionne plusieurs listes de chunks classés (Reciprocal Rank Fusion).

    Score d'un chunk = somme de 1 / (k + rang) sur chaque liste où il
    apparaît. Un chunk trouvé à la fois par la recherche sémantique et par
    la recherche lexicale remonte donc naturellement en tête.
    """
    scores = {}
    chunks_by_key = {}

    for results in result_lists:
        for rank, chunk in enumerate(results, start=1):
            key = (chunk.document_id, chunk.chunk_index)
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)
            chunks_by_key.setdefault(key, chunk)

    ordered_keys = sorted(scores, key=scores.get, reverse=True)
    return [chunks_by_key[key] for key in ordered_keys[:limit]]


# ---------------------------------------------------------------------------


@router.post("/ask")
def ask(request: QuestionRequest, db: Session = Depends(get_db)):
    """Pose une question au modèle LLM Qwen4 avec recherche sémantique.

    1. Encode la question en vecteur
    2. Recherche les chunks les plus similaires dans la base
    3. Envoie les chunks pertinents au LLM comme contexte
    4. Retourne la réponse du LLM
    """
    logger.info(f"[ASK] Question reçue: {request.question[:100]}...")
    logger.info(f"[ASK] Historique: {len(request.history)} messages")
    
    # Encoder la question en vecteur
    logger.info("[ASK] Encodage de la question en vecteur...")
    question_embedding = embedding_model.encode(
        [request.question],
        normalize_embeddings=True
    )[0]
    logger.info("[ASK] Vecteur encodé")

    # Rechercher les chunks les plus similaires
    logger.info("[ASK] Recherche sémantique en cours...")
    chunk_repo = DocumentChunkRepository(db)
    similar_chunks = chunk_repo.search_similar(
        query_embedding=question_embedding.tolist(),
        limit=5
    )
    logger.info(f"[ASK] Recherche sémantique: {len(similar_chunks)} chunks trouvés")

    # Vérifier si le RAG est vide
    if not similar_chunks:
        logger.warning("[ASK] RAG vide : aucun chunk trouvé pour cette question")
        raise HTTPException(
            status_code=404,
            detail="Aucun document pertinent trouvé dans la base de connaissances. Veuillez d'abord ingérer des documents."
        )

    # AJOUT : recherche lexicale puis fusion avec les résultats sémantiques.
    # En cas d'échec de la recherche lexicale, on garde uniquement les
    # résultats sémantiques (comportement d'origine).
    try:
        logger.info("[ASK] Recherche lexicale BM25 en cours...")
        lexical_chunks = search_lexical(db, request.question, limit=5)
        logger.info(f"[ASK] Recherche lexicale: {len(lexical_chunks)} chunks trouvés")
        similar_chunks = reciprocal_rank_fusion(
            [similar_chunks, lexical_chunks],
            limit=5
        )
        logger.info(f"[ASK] Fusion RRF: {len(similar_chunks)} chunks finaux")
    except Exception:
        db.rollback()
        logger.exception("[ASK] Recherche lexicale échouée, repli sur la recherche sémantique seule")

    # Construire le contexte avec les chunks pertinents, en incluant la date du document
    if similar_chunks:
        # Récupérer les documents pour avoir les dates
        logger.info("[ASK] Récupération des métadonnées des documents...")
        doc_ids = list(set(chunk.document_id for chunk in similar_chunks))
        documents = {doc.id: doc for doc in db.query(Document).filter(Document.id.in_(doc_ids)).all()}
        logger.info(f"[ASK] {len(documents)} documents récupérés")
        
        context_parts = []
        for chunk in similar_chunks:
            doc = documents.get(chunk.document_id)
            doc_date = doc.document_date.isoformat() if doc and doc.document_date else "date inconnue"
            doc_name = doc.filename if doc else "nom inconnu"
            # Utiliser le titre de la section si disponible, sinon "Section inconnue"
            section_title = chunk.title if hasattr(chunk, 'title') and chunk.title else "Section inconnue"
            # Format : Nom du document - Date du document - Titre de la section
            source_label = f"{doc_name} - {doc_date} - {section_title}"
            context_parts.append(
                f"[Source: {source_label}]\n{chunk.content}"
            )
        context = "\n\n---\n\n".join(context_parts)
        logger.info(f"[ASK] Contexte construit: {len(context)} caractères")
    else:
        context = "Aucun document pertinent trouvé."

    # Prompt système avec le contexte
    system_prompt = f"""Tu es un assistant technique expert. Utilise le contexte suivant pour répondre à la question de l'utilisateur.

CONTEXTE:
{context}

RÈGLES IMPORTANTES:
- Réponds UNIQUEMENT en utilisant les informations du contexte fourni ci-dessus.
- Si la réponse à la question ne se trouve PAS dans le contexte, réponds exactement : "Je ne sais pas."
- N'invente jamais d'informations.
- Ne déduis pas de réponses qui ne sont pas explicitement mentionnées dans le contexte.
- Si plusieurs documents se contredisent, PRIORISE le document avec la date la plus récente.
- À la fin de ta réponse, cite TOUJOURS la ou les sources utilisées au format exact :
  "Sources : Nom du document - Date du document - Titre de la section"
  Exemple : "Sources : SPEC-V8T-002.pdf - 2025-06-15 - Configuration moteur"
- Si la question est en français, réponds en français. Sinon, réponds en anglais."""

    # Convertir l'historique en format pour le LLM
    history = [{"role": msg.role, "content": msg.content} for msg in request.history] if request.history else None
    logger.info(f"[ASK] Historique converti: {len(history) if history else 0} messages")

    # Appeler le LLM avec le contexte et l'historique
    logger.info("[ASK] Appel du LLM en cours...")
    degraded_mode = False
    try:
        answer = ask_llm(
            prompt=request.question,
            system=system_prompt,
            max_tokens=2048,
            history=history
        )
    except (LLMTimeoutError, LLMQuotaExceededError, LLMError) as e:
        # Mode dégradé : le LLM n'est pas disponible, on affiche les chunks les plus proches
        logger.warning(f"[ASK] LLM indisponible, passage en mode dégradé: {str(e)}")
        degraded_mode = True
        
        # Construire une réponse à partir des chunks les plus proches
        chunks_text = []
        for i, chunk in enumerate(similar_chunks, 1):
            doc = documents.get(chunk.document_id)
            doc_name = doc.filename if doc else "Document inconnu"
            doc_date = doc.document_date.isoformat() if doc and doc.document_date else "date inconnue"
            section_title = chunk.title if hasattr(chunk, 'title') and chunk.title else "Section inconnue"
            
            chunks_text.append(
                f"**Source {i} : {doc_name} - {doc_date} - {section_title}**\n\n"
                f"{chunk.content[:500]}{'...' if len(chunk.content) > 500 else ''}"
            )
        
        answer = (
            "⚠️ **Mode dégradé** : Le service de génération de réponses est temporairement indisponible.\n\n"
            "Voici les documents les plus pertinents trouvés pour votre question :\n\n"
            + "\n\n---\n\n".join(chunks_text)
        )
    
    logger.info(f"[ASK] Réponse reçue: {len(answer)} caractères (mode dégradé: {degraded_mode})")
    logger.info(f"[ASK] Réponse: {answer[:200]}...")

    return {
        "result": answer,
        "degraded_mode": degraded_mode,
        "sources": [
            {
                "document_id": chunk.document_id,
                "document_name": documents.get(chunk.document_id).filename if documents.get(chunk.document_id) else "nom inconnu",
                "document_date": documents.get(chunk.document_id).document_date.isoformat() if documents.get(chunk.document_id) and documents.get(chunk.document_id).document_date else None,
                "section_title": chunk.title if hasattr(chunk, 'title') and chunk.title else None,
                "chunk_index": chunk.chunk_index,
                "content_preview": chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content
            }
            for chunk in similar_chunks
        ]
    }