import sys
from pathlib import Path

from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
from sentence_transformers import SentenceTransformer

from backend.llm import ask_llm

BASE_DIR = Path("/var/hackaton")
IMAGE_EXTENSIONS = {".png"}
PLAIN_TEXT_EXTENSIONS = {".json", ".txt", ".md"}
MODEL_NAME = "BAAI/bge-m3"

model = SentenceTransformer(MODEL_NAME)
_converter = None


IMAGE_PROMPT = (
    "Tu analyses un document technique. Décris précisément cette image en français : "
    "type (schéma, graphique, tableau, photo), éléments et composants, "
    "relations/flèches/flux, valeurs et légendes. Transcris tout le texte visible. Si un schéma ou un graphique est représenté, fais un tableau."
)


def list_files(base_dir: Path = BASE_DIR) -> list[Path]:
    """Tous les fichiers du dossier (récursif)"""
    return sorted(p for p in Path(base_dir).rglob("*") if p.is_file())


def describe_image(path: str | Path) -> str:
    """Description d'un schéma/image par Qwen (vision)"""
    return ask_llm(IMAGE_PROMPT, image_path=str(path), max_tokens=2000)


def read_file(path: str | Path) -> str:
    """Retourne le contenu d'un fichier en texte/markdown (PDF, HTML, MD, JSON...) ; les images sont décrites par Qwen"""
    global _converter
    path = Path(path)
    if path.suffix.lower() in IMAGE_EXTENSIONS:
        return describe_image(path)
    if path.suffix.lower() in PLAIN_TEXT_EXTENSIONS:
        return path.read_text(encoding="utf-8", errors="replace")
    if _converter is None:
        _converter = DocumentConverter()
    return _converter.convert(path).document.export_to_markdown()

def hybrid_chunk_file(path: str | Path, max_chars: int = 1000, overlap: int = 100) -> list[str]:
    """Chunk un fichier en utilisant le chunking hybride"""
    print(path)
    global _converter
    if _converter is None:
        _converter = DocumentConverter()
    doc = _converter.convert(path).document
    chunker = HybridChunker(max_chars=max_chars, overlap=overlap)
    chunks = list(chunker.chunk(doc))
    embedding_texts = [chunk.text for chunk in chunks]
    embeddings = model.encode(
        embedding_texts,
        normalize_embeddings=True,
        batch_size=32,
    )
    for embedding in embeddings:
        print(embedding.shape)
        print(embedding)

if __name__ == "__main__":
    # Sans argument : liste les fichiers ; avec un chemin : affiche son contenu
    hybrid_chunk_file(Path(f"{BASE_DIR}/sources/refroidissement_freins_ducts.html"))