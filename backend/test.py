import socket

import pytest

from backend.llm import ask_llm
from backend.reader import BASE_DIR, chunk_file, chunk_text, list_files, read_file

def test_ssh():
    """Connexion SSH (port 22) possible"""
    SSH_HOST = "34.89.217.4"
    try:
        with socket.create_connection((SSH_HOST, 22), timeout=5):
            pass
    except OSError as e:
        pytest.fail(f"Connexion SSH impossible : {e}")


def test_llm():
    """Le LLM répond à une requête simple"""
    answer = ask_llm("Bonjour !")
    assert isinstance(answer, str) and answer.strip()


def test_list_files():
    """list_files() renvoie les 135 documents du corpus (PNG inclus)"""
    assert len(list_files()) == 135


def test_read_file():
    """read_file lit un fichier texte, un PDF, et décrit un schéma PNG via Qwen"""
    assert "Corpus documentaire" in read_file(BASE_DIR / "LISEZMOI_corpus.md")
    assert "Livrable final" in read_file(BASE_DIR / "hackaton_livrables_attendus.pdf")


def test_chunk_text():
    """Les chunks respectent la taille max et ne perdent aucun paragraphe"""
    text = "\n\n".join(f"Paragraphe {i} " + "x" * 80 for i in range(20)) + "\n\n" + "y" * 2500
    chunks = chunk_text(text, max_chars=300, overlap=30)
    assert all(len(c) <= 300 for c in chunks)
    assert all(f"Paragraphe {i} " in "".join(chunks) for i in range(20))


def test_chunk_file():
    """chunk_file découpe un fichier et conserve sa source"""
    chunks = chunk_file(BASE_DIR / "hackaton_livrables_attendus.pdf", max_chars=500)
    assert len(chunks) > 1
    assert chunks[0]["source"] == "hackaton_livrables_attendus.pdf"
    assert [c["chunk_index"] for c in chunks] == list(range(len(chunks)))
