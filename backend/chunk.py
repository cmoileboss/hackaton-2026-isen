"""Module combiné: lecture de documents, chunking et extraction de métadonnées."""

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Ajouter le répertoire parent au path AVANT les imports backend
sys.path.insert(0, str(Path(__file__).parent.parent))

from docling.chunking import HybridChunker
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer

from backend.database.database import SessionLocal
from backend.database.repositories import DocumentRepository, DocumentChunkRepository
from backend.llm import ask_llm
from backend.logger import logger

# Configuration
BASE_DIR = Path("/var/hackaton/sources")
IMAGE_EXTENSIONS = {".png"}
PLAIN_TEXT_EXTENSIONS = {".json", ".txt"}  # lus tels quels, sans Docling
MODEL_NAME = "BAAI/bge-m3"
MAX_TOKENS = 1024  # taille max d'un chunk, en tokens bge-m3

model = SentenceTransformer(MODEL_NAME)
model.max_seq_length = MAX_TOKENS

_hf_tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
_chunker = HybridChunker(
    tokenizer=HuggingFaceTokenizer(tokenizer=_hf_tokenizer, max_tokens=MAX_TOKENS),
    merge_peers=True,
)

opts = PdfPipelineOptions()
opts.do_ocr = False
opts.do_table_structure = False

_converter = DocumentConverter(
    format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)}
)


# Prompts
IMAGE_PROMPT = (
    "Tu analyses un document technique. Décris précisément cette image en français : "
    "type (schéma, graphique, tableau, photo), éléments et composants, "
    "relations/flèches/flux, valeurs et légendes. Transcris tout le texte visible. "
    "Si un schéma ou un graphique est représenté, fais un tableau."
)

METADATA_PROMPT = """Analyse ce document technique et extrais les métadonnées suivantes au format JSON :
- reference : la référence du document (ex: AERO-L24-01)
- revision : la révision du document (ex: A, B, 1.0, etc.)
- date : la date du document au format JJ/MM/AAAA
- vehicule : le véhicule concerné (ex: Libeccio L24, Mistral M26, etc.)

Réponds UNIQUEMENT avec le JSON valide, sans texte additionnel. Si une information n'est pas trouvée, mets null."""


# ============================================================================
# Fonctions de lecture de documents
# ============================================================================

def compute_file_hash(path: str | Path) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def list_files(base_dir: Path = BASE_DIR) -> list[Path]:
    """Tous les fichiers du dossier (récursif)"""
    return sorted(p for p in Path(base_dir).rglob("*") if p.is_file())


def describe_image(path: str | Path) -> str:
    """Description d'un schéma/image par Qwen (vision)"""
    return ask_llm(IMAGE_PROMPT, image_path=str(path), max_tokens=2000)


def read_plain_text(path: Path) -> str:
    """Lit un .txt/.json. Le JSON est ré-indenté pour être lisible."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".json":
        try:
            text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
        except json.JSONDecodeError:
            pass
    return text


def convert_file(path: str | Path):
    """Lit un fichier UNE SEULE FOIS. Retourne (texte, doc_docling ou None).

    - PNG : description via LLM vision (doc = None)
    - TXT/JSON : lecture directe (doc = None)
    - PDF/HTML/MD/DOCX... : conversion Docling (doc = DoclingDocument)
    """
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix in IMAGE_EXTENSIONS:
        return describe_image(path), None
    if suffix in PLAIN_TEXT_EXTENSIONS:
        return read_plain_text(path), None

    doc = _converter.convert(path).document
    return doc.export_to_markdown(), doc


def read_file(path: str | Path) -> str:
    """Retourne le contenu d'un fichier en texte/markdown."""
    content, _ = convert_file(path)
    return content


# ============================================================================
# Fonctions de chunking
# ============================================================================

def chunk_plain_text(text: str, max_tokens: int = MAX_TOKENS) -> list[str]:
    """Découpe un texte brut par paragraphes/lignes sans dépasser max_tokens."""

    def n_tokens(s: str) -> int:
        return len(_hf_tokenizer.encode(s, add_special_tokens=False))

    # Unités : paragraphes, puis lignes si un paragraphe est trop long
    units: list[str] = []
    for para in text.split("\n\n"):
        if not para.strip():
            continue
        if n_tokens(para) <= max_tokens:
            units.append(para)
        else:
            units.extend(line for line in para.split("\n") if line.strip())

    chunks: list[str] = []
    current, current_len = [], 0
    for unit in units:
        ids = _hf_tokenizer.encode(unit, add_special_tokens=False)
        # Ligne seule trop longue : coupe dure en tokens
        if len(ids) > max_tokens:
            if current:
                chunks.append("\n\n".join(current))
                current, current_len = [], 0
            for i in range(0, len(ids), max_tokens):
                chunks.append(_hf_tokenizer.decode(ids[i:i + max_tokens]))
            continue
        if current and current_len + len(ids) > max_tokens:
            chunks.append("\n\n".join(current))
            current, current_len = [], 0
        current.append(unit)
        current_len += len(ids) + 2  # marge pour le séparateur
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def extract_section_title(text: str) -> str | None:
    """Extrait le titre de section d'un chunk (markdown #, ##, ###)."""
    lines = text.strip().split("\n")
    for line in lines[:5]:  # Chercher dans les 5 premières lignes
        line = line.strip()
        if line.startswith("#"):
            # Enlever les # et espaces
            title = line.lstrip("#").strip()
            if title:
                return title[:500]  # Limiter à 500 caractères
    return None


def build_chunks(path: Path, content: str, doc) -> list[dict[str, Any]]:
    """Prépare les chunks selon le type de fichier."""
    suffix = path.suffix.lower()

    if suffix in IMAGE_EXTENSIONS:
        # Image : un seul chunk avec tout le contenu
        texts = [content]
        titles = [None]
    elif doc is None:
        # TXT / JSON : découpage par tokens
        texts = chunk_plain_text(content)
        titles = [extract_section_title(t) for t in texts]
    else:
        # Docling : chunking hybride, texte contextualisé (titres de section inclus)
        chunks = list(_chunker.chunk(dl_doc=doc))
        texts = [_chunker.contextualize(chunk=c) for c in chunks]
        # Extraire les titres depuis les chunks Docling
        titles = []
        for c in chunks:
            # Docling peut avoir des métadonnées avec le titre
            title = None
            if hasattr(c, "meta") and c.meta:
                title = getattr(c.meta, "headings", None) or getattr(c.meta, "title", None)
            if not title:
                title = extract_section_title(c.text)
            titles.append(title[:500] if title else None)

    # Filtrer les chunks vides
    filtered = [(t, title) for t, title in zip(texts, titles) if t and t.strip()]
    texts, titles = zip(*filtered) if filtered else ([], [])

    return [{"chunk_index": i, "title": title, "content": t} for i, (t, title) in enumerate(zip(texts, titles))]


def parse_date(value: Any):
    """JJ/MM/AAAA -> date, None si absent ou invalide."""
    if not value or not isinstance(value, str):
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def should_skip_document(content: str) -> tuple[bool, str]:
    """Vérifie si le document doit être ignoré.
    
    Retourne (skip, raison) :
    - (True, "brouillon") si le document contient "brouillon"
    - (True, "à ne pas diffuser") si le document contient "à ne pas diffuser"
    - (False, "") sinon
    """
    content_lower = content.lower()
    if "brouillon" in content_lower:
        return True, "brouillon"
    if "à ne pas diffuser" in content_lower:
        return True, "à ne pas diffuser"
    return False, ""


def process_document(path: str | Path) -> None:
    """Traite un document complet : lecture, métadonnées, chunks, sauvegarde BDD."""
    path = Path(path)
    logger.info(f"[CHUNK] Traitement de: {path}")

    # 0. Calculer le hash du fichier pour détecter les doublons
    file_hash = compute_file_hash(str(path))
    
    # Vérifier si le document existe déjà avec le même hash
    session = SessionLocal()
    try:
        doc_repo = DocumentRepository(session)
        existing_doc = doc_repo.get_by_file_hash(file_hash)
        if existing_doc:
            logger.info(f"[CHUNK] Document déjà en base avec le même hash, ignoré: {path.name}")
            return
    finally:
        session.close()

    # 1. Lire le contenu du document (une seule conversion Docling)
    logger.info(f"[CHUNK] Lecture du fichier: {path.name}")
    content, doc = convert_file(path)
    if not content or not content.strip():
        logger.error(f"[CHUNK] Document vide: {path.name}")
        raise ValueError("document vide après lecture")
    logger.info(f"[CHUNK] Contenu lu: {len(content)} caractères")

    # 1.5. Vérifier si le document doit être ignoré (brouillon, à ne pas diffuser)
    skip, reason = should_skip_document(content)
    if skip:
        logger.warning(f"[CHUNK] Document ignoré ({reason}): {path.name}")
        return

    # 2. Extraire les métadonnées via LLM
    logger.info(f"[CHUNK] Extraction des métadonnées via LLM...")
    metadata = extract_metadata_with_llm(content)
    logger.info(f"[CHUNK] Métadonnées extraites: {metadata}")

    # 3. Chunks
    logger.info(f"[CHUNK] Création des chunks...")
    chunks_data = build_chunks(path, content, doc)
    if not chunks_data:
        logger.error(f"[CHUNK] Aucun chunk produit pour: {path.name}")
        raise ValueError("aucun chunk produit")
    logger.info(f"[CHUNK] {len(chunks_data)} chunks créés")

    # 4. Embeddings
    logger.info(f"[CHUNK] Calcul des embeddings...")
    embeddings = model.encode(
        [c["content"] for c in chunks_data], normalize_embeddings=True, batch_size=32
    )
    for chunk_data, embedding in zip(chunks_data, embeddings):
        chunk_data["embedding"] = embedding.tolist()
    logger.info(f"[CHUNK] Embeddings calculés pour {len(chunks_data)} chunks")

    # 5. Sauvegarde en base
    session = SessionLocal()
    try:
        doc_repo = DocumentRepository(session)
        chunk_repo = DocumentChunkRepository(session)

        # Recherche par chemin complet si le repo le permet (évite de confondre
        # deux fichiers de même nom dans des sous-dossiers différents)
        get_by_filepath = getattr(doc_repo, "get_by_filepath", None)
        if get_by_filepath:
            existing_doc = get_by_filepath(str(path))
        else:
            existing_doc = doc_repo.get_by_filename(path.name)

        doc_data = {
            "filename": path.name,
            "filepath": str(path),
            "format": path.suffix.lower().lstrip("."),
            "reference_code": metadata.get("reference"),
            "revision": metadata.get("revision"),
            "document_date": parse_date(metadata.get("date")),
            "vehicle": metadata.get("vehicule"),
            "raw_content": content,
            "processed_content": content,
            "file_hash": file_hash
        }

        if existing_doc:
            logger.info(f"[CHUNK] Document déjà existant: {path.name}, mise à jour...")
            chunk_repo.delete_by_document_id(existing_doc.id)
            document = doc_repo.update(existing_doc.id, **doc_data)
        else:
            logger.info(f"[CHUNK] Création du document: {path.name}")
            document = doc_repo.create(**doc_data)

        for chunk_data in chunks_data:
            chunk_data["document_id"] = document.id

        created_chunks = chunk_repo.bulk_create(chunks_data)
        logger.info(f"[CHUNK] {len(created_chunks)} chunks sauvegardés pour {path.name}")
        logger.info(f"[CHUNK] Traitement terminé: {path.name}")
    except Exception as e:
        logger.error(f"[CHUNK] Erreur lors du traitement de {path.name}: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def process_all_documents(base_dir: Path = BASE_DIR) -> dict[str, Any]:
    """Traite tous les documents du dossier.

    Une erreur sur un fichier n'interrompt pas le traitement des suivants.
    Retourne {"ok": [fichiers traités], "errors": {fichier: message}}.
    """
    logger.info(f"[CHUNK] Début du traitement de tous les documents dans {base_dir}")
    ok: list[str] = []
    errors: dict[str, str] = {}
    for file_path in list_files(base_dir):
        try:
            process_document(file_path)
            ok.append(str(file_path))
        except Exception as e:
            errors[str(file_path)] = f"{type(e).__name__}: {e}"
            logger.error(f"[CHUNK] Erreur sur {file_path.name}: {e}")
    logger.info(f"[CHUNK] Terminé : {len(ok)} fichiers traités, {len(errors)} en erreur")
    return {"ok": ok, "errors": errors}


# ============================================================================
# Fonctions d'extraction de métadonnées
# ============================================================================

def extract_metadata_with_llm(text: str) -> dict[str, Any]:
    """Extrait les métadonnées d'un texte via le LLM."""
    response = ask_llm(
        METADATA_PROMPT,
        content=text[:8000],  # Limite pour éviter les problèmes de tokens
        max_tokens=1024,
    )

    # Nettoyer la réponse (enlever les backticks markdown si présents)
    response = (response or "").strip()
    if response.startswith("```json"):
        response = response[7:]
    if response.startswith("```"):
        response = response[3:]
    if response.endswith("```"):
        response = response[:-3]

    try:
        data = json.loads(response.strip())
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError as e:
        return {"error": f"Erreur de parsing JSON: {e}", "raw_response": response}


def extract_file_metadata(path: str | Path) -> dict[str, Any]:
    """Extrait les métadonnées d'un fichier (système + contenu du document)."""
    path = Path(path)

    if not path.exists():
        return {"error": f"Fichier non trouvé: {path}"}

    stat = path.stat()
    system_metadata = {
        "nom_fichier": path.name,
        "chemin": str(path),
        "date_modification": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "date_creation": datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
        "sha256": compute_file_hash(path),
    }

    try:
        content = read_file(path)
        doc_metadata = extract_metadata_with_llm(content)
    except Exception as e:
        doc_metadata = {"error": f"Erreur extraction LLM: {e}"}

    return {**system_metadata, **doc_metadata}


def extract_all_metadata(base_dir: Path = BASE_DIR) -> list[dict[str, Any]]:
    """Extrait les métadonnées de tous les fichiers d'un répertoire."""
    results = []
    for file_path in list_files(base_dir):
        print(f"Extraction des métadonnées pour: {file_path.name}")
        results.append(extract_file_metadata(file_path))
    return results


def save_metadata(metadata: Any, output_path: str | Path) -> None:
    """Sauvegarde les métadonnées dans un fichier JSON."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2, default=str)


# ============================================================================
# Point d'entrée principal
# ============================================================================

if __name__ == "__main__":
    process_all_documents()