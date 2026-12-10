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
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8001 --root-path  /proxy/8001
```

## Lancer le front

Prérequis : [Node.js](https://nodejs.org) 20 ou plus, et l'API lancée sur le port 8001 (voir ci-dessus).

Dans un second terminal, depuis la racine du projet :

```
cd frontend
npm install
npm start
```

`npm start` compile le front puis le sert sur le port 3000. Ouvrez-le :

- **sur la Webconsole** : `http://<adresse-de-la-VM>:13337/proxy/3000/` (avec le `/` final) ;
- **en local** : http://localhost:3000.

Le front appelle l'API avec des chemins relatifs (`./llm/ask`, `./database/...`) : le serveur du port 3000 les redirige vers l'API sur `localhost:8001`, quel que soit le préfixe ajouté par le proxy.

Pour développer avec rechargement automatique, utilisez `npm run dev` :

- en local : `npm run dev`, puis http://localhost:3000 ;
- sur la Webconsole : `BASE_PATH=/absproxy/3000/ npm run dev`, puis `http://<adresse-de-la-VM>:13337/absproxy/3000/`.

Si l'API tourne sur une autre adresse que `localhost:8001`, copiez `frontend/.env.example` en `frontend/.env` et modifiez `BACKEND_URL`.

Pour la mise en production (build et configuration Nginx), voir [frontend/README.md](frontend/README.md).
