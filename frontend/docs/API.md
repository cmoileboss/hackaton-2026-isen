# Routes du backend utilisées par le front

Le front n'appelle que des routes qui existent déjà dans `backend/` : il n'exige aucune modification du backend.

| Route | Fichier | Usage dans le front |
|---|---|---|
| `POST /llm/ask` | `backend/api/endpoints/llm_endpoints.py` | Poser une question au RAG + LLM |
| `GET /database/document/get-by-id/{id}` | `backend/api/endpoints/database_endpoints.py` | Afficher le nom, la référence et le véhicule des documents sources |
| `GET /openapi.json` | publié automatiquement par FastAPI | Vérifier toutes les 20 s que le serveur répond |

## POST /llm/ask

Corps envoyé (schéma `QuestionRequest`, `backend/api/schemas.py`) :
```json
{ "question": "Comment diagnostiquer une surchauffe moteur ?" }
```
La question fait 1 à 2000 caractères ; le front bloque la saisie au-delà.

Réponse lue par le front :
```json
{
  "result": "Texte de la réponse du LLM (Markdown possible)",
  "sources": [
    { "document_id": 12, "chunk_index": 3, "content_preview": "200 premiers caractères du passage..." }
  ]
}
```
- `result` est affiché comme réponse ; le gras, les titres, les listes et le code Markdown sont mis en forme.
- Chaque source est affichée sous la réponse ; un clic montre `content_preview`.

Erreurs :

| Code HTTP | Message affiché |
|---|---|
| pas de réponse / 502 / 503 | Serveur injoignable |
| délai dépassé (150 s par défaut) / 504 | Le LLM met trop de temps à répondre |
| 422 | Question refusée par le serveur |
| 404 | Route introuvable : vérifier `VITE_API_URL` |
| 500 | Erreur du serveur (recherche documentaire ou LLM) |

Chaque erreur propose un bouton « Réessayer ».

## GET /database/document/get-by-id/{id}

Le front lit dans `result` les champs `filename`, `reference_code`, `revision` et `vehicle` du document (modèle `Document`, `backend/database/models.py`). Chaque document n'est demandé qu'une fois. Si la route échoue, le front affiche simplement « Document n°{id} ».

## Ce que le backend actuel ne fournit pas

Ces fonctions du sujet n'ont pas de route côté backend ; le front ne les affiche donc pas pour l'instant :

- indice de confiance et statut « je ne sais pas » renvoyés explicitement ;
- bascule sur le LLM de secours et mode dégradé (recherche brute sans LLM) ;
- filtres par véhicule ou par catégorie dans la question ;
- enregistrement des conversations côté serveur (le front les garde dans le navigateur).
