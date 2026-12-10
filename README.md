# Hackaton 2026 Isen - Les Petits Pédestres  

Projet du groupe Les Petits Pédestres pour le hackaton du 10 décembre 2026.

## Installation

```
python -m venv .venv
source .venv/bin/activate
```

Installez ensuite les dépendances :

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Pour quitter l'environnement virtuel, exécutez `deactivate`.


## Lancer l'API

```
python -m uvicorn main:app --port 8001 --root-path  /proxy/8001
```

## Lancer le front

Prérequis : [Node.js](https://nodejs.org) 20 ou plus, et l'API lancée sur le port 8001 (voir ci-dessus).

Dans un second terminal, depuis la racine du projet :

```
cd frontend
npm install
npm run dev
```

Le front est alors accessible sur http://localhost:3000. Il redirige automatiquement les appels `/llm`, `/database` et `/openapi.json` vers l'API sur `localhost:8001`.

Si l'API tourne sur une autre adresse, copiez `frontend/.env.example` en `frontend/.env` et modifiez `BACKEND_URL`.

Pour la mise en production (build et configuration Nginx), voir [frontend/README.md](frontend/README.md).
