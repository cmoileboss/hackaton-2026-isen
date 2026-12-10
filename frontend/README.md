# Front — Assistant technique de stand

Interface web de l'assistant : le technicien pose une question en langage naturel, le backend (`backend/`, RAG + LLM) répond en s'appuyant sur la documentation de l'écurie, et le front affiche les documents sources.

- Conversation avec historique (gardé dans le navigateur)
- Sources de chaque réponse : document, référence, révision, véhicule, extrait du passage
- Voyant de disponibilité du serveur et messages d'erreur clairs avec « Réessayer »
- Export PDF de la conversation, interface en français ou en anglais

## Arborescence

```
frontend/
├── index.html            page unique
├── package.json
├── vite.config.js        serveur de dev (port 3000) et redirection vers l'API
├── .env.example          variables de configuration
├── docs/API.md           routes du backend utilisées
├── public/               fichiers servis tels quels (favicon)
└── src/
    ├── main.js           point d'entrée
    ├── config.js         adresse de l'API, délais, limites
    ├── state.js          état partagé
    ├── api/client.js     appels au backend et traduction des erreurs
    ├── i18n/             textes FR / EN
    ├── ui/
    │   ├── chat.js       envoi des questions, reprise sur erreur
    │   ├── messages.js   affichage des réponses et des sources
    │   ├── history.js    conversations
    │   ├── health.js     disponibilité du serveur
    │   └── toast.js      messages brefs
    ├── utils/dom.js
    └── styles/main.css
```

## Lancer en développement

Prérequis : Node.js 20 ou plus, et l'API lancée (voir le README à la racine, port 8001).

```bash
cd frontend
npm install
cp .env.example .env      # adapter BACKEND_URL si l'API n'est pas sur localhost:8001
npm run dev               # http://localhost:3000
```

Le serveur de développement redirige `/llm`, `/database` et `/openapi.json` vers l'API : pas de configuration CORS à faire.

## Mettre en production

```bash
cd frontend
npm ci
npm run build             # produit frontend/dist/
```

Faire servir `dist/` par Nginx, avec l'API derrière le même domaine :

```nginx
server {
    listen 443 ssl;
    root /var/www/assistant/dist;

    location / {
        try_files $uri /index.html;
    }
    location ~ ^/(llm|database|openapi\.json) {
        proxy_pass http://127.0.0.1:8001;
        proxy_read_timeout 150s;      # le backend attend le LLM jusqu'à 120 s
    }
}
```

Si l'API est publiée ailleurs (par exemple derrière le proxy de la Webconsole avec `--root-path /proxy/8001`), indiquer ce préfixe dans `VITE_API_URL` avant `npm run build`.
