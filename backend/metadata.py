"""Module d'extraction des métadonnées des documents."""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.reader import read_file, list_files, BASE_DIR
from backend.llm import ask_llm


METADATA_PROMPT = """Analyse ce document technique et extrais les métadonnées suivantes au format JSON :
- reference : la référence du document (ex: AERO-L24-01)
- revision : la révision du document (ex: A, B, 1.0, etc.)
- date : la date du document au format JJ/MM/AAAA
- vehicule : le véhicule concerné (ex: Libeccio L24, Mistral M26, etc.)

Réponds UNIQUEMENT avec le JSON valide, sans texte additionnel. Si une information n'est pas trouvée, mets null."""


def extract_metadata_with_llm(text: str) -> dict[str, Any]:
    """Extrait les métadonnées d'un texte via le LLM."""
    response = ask_llm(
        METADATA_PROMPT,
        content=text[:8000],  # Limite pour éviter les problèmes de tokens
        max_tokens=1024
    )
    
    # Nettoyer la réponse (enlever les backticks markdown si présents)
    response = response.strip()
    if response.startswith("```json"):
        response = response[7:]
    if response.startswith("```"):
        response = response[3:]
    if response.endswith("```"):
        response = response[:-3]
    
    try:
        return json.loads(response.strip())
    except json.JSONDecodeError as e:
        return {"error": f"Erreur de parsing JSON: {e}", "raw_response": response}


def extract_file_metadata(path: str | Path) -> dict[str, Any]:
    """Extrait les métadonnées d'un fichier (système + contenu du document)."""
    path = Path(path)
    
    if not path.exists():
        return {"error": f"Fichier non trouvé: {path}"}
    
    # Métadonnées système
    stat = path.stat()
    system_metadata = {
        "nom_fichier": path.name,
        "chemin": str(path),
        "date_modification": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "date_creation": datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
    }
    
    # Extraire les métadonnées du document via LLM
    try:
        content = read_file(path)
        doc_metadata = extract_metadata_with_llm(content)
    except Exception as e:
        doc_metadata = {"error": f"Erreur extraction LLM: {e}"}
    
    return {
        **system_metadata,
        **doc_metadata
    }


def extract_all_metadata(base_dir: Path = BASE_DIR) -> list[dict[str, Any]]:
    """Extrait les métadonnées de tous les fichiers d'un répertoire."""
    files = list_files(base_dir)
    results = []
    
    for file_path in files:
        print(f"Extraction des métadonnées pour: {file_path.name}")
        metadata = extract_file_metadata(file_path)
        results.append(metadata)
    
    return results


def save_metadata(metadata: dict[str, Any], output_path: str | Path) -> None:
    """Sauvegarde les métadonnées dans un fichier JSON."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        metadata = extract_file_metadata(Path(sys.argv[1]))
        print(json.dumps(metadata, ensure_ascii=False, indent=2))
    else:
        all_metadata = extract_all_metadata()
        print(json.dumps(all_metadata, ensure_ascii=False, indent=2))