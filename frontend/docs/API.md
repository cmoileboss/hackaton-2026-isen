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

| Code HTTP | Cas côté backend | Message affiché |
|---|---|---|
| 404 avec un `detail` | aucun chunk trouvé (RAG vide) | « Aucun document trouvé » (avertissement, pas une panne) |
| 404 `Not Found` | route inexistante | Route introuvable : vérifier `VITE_API_URL` |
| 429 | `LLMQuotaExceededError` | Quota du LLM dépassé |
| 504, ou pas de réponse sous 150 s | `LLMTimeoutError` | Le LLM met trop de temps à répondre |
| 500 | `LLMError` ou erreur serveur | Erreur du serveur |
| 422 | question vide ou trop longue | Question refusée par le serveur |
| pas de réponse / 502 / 503 | API arrêtée | Serveur injoignable |

Le message renvoyé par le backend dans `detail` est affiché sous le message principal.
Chaque erreur, sauf « Aucun document trouvé », propose un bouton « Réessayer ».

## GET /database/document/get-by-id/{id}

Le front lit dans `result` les champs `filename`, `reference_code`, `revision` et `vehicle` du document (modèle `Document`, `backend/database/models.py`). Chaque document n'est demandé qu'une fois. Si la route échoue, le front affiche simplement « Document n°{id} ».

## Ce que le backend actuel ne fournit pas

Ces fonctions du sujet n'ont pas de route côté backend ; le front ne les affiche donc pas pour l'instant :

- indice de confiance et statut « je ne sais pas » renvoyés explicitement ;
- bascule sur le LLM de secours et mode dégradé (recherche brute sans LLM) ;
- filtres par véhicule ou par catégorie dans la question ;
- enregistrement des conversations côté serveur (le front les garde dans le navigateur).
