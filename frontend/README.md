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

## Lancer le front

Prérequis : Node.js 20 ou plus, et l'API lancée (voir le README à la racine, port 8001).

```bash
cd frontend
npm install
npm start                 # compile puis sert le front sur le port 3000
```

- Sur la Webconsole : ouvrir `http://<adresse-de-la-VM>:13337/proxy/3000/` (avec le `/` final).
- En local : ouvrir http://localhost:3000.

Le front appelle l'API avec des chemins relatifs (`./llm/ask`, `./database/...`). Le serveur du port 3000 les redirige vers l'API (`BACKEND_URL`, par défaut `http://localhost:8001`), quel que soit le préfixe ajouté devant par un proxy. Pas de configuration CORS à faire.

### Développement avec rechargement automatique

```bash
npm run dev                                  # en local : http://localhost:3000
BASE_PATH=/absproxy/3000/ npm run dev        # Webconsole : http://<adresse-de-la-VM>:13337/absproxy/3000/
```

En mode développement, les fichiers sont demandés avec des chemins absolus : derrière la Webconsole, il faut passer par `/absproxy/3000/` (qui conserve le préfixe) et indiquer ce préfixe dans `BASE_PATH`. Avec `/proxy/3000/`, la page s'affiche mais les scripts renvoient une erreur 404.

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

Le site compilé utilise des chemins relatifs : il peut aussi être servi sous un sous-chemin (par exemple `/assistant/`), à condition que les appels `<sous-chemin>/llm/...` et `<sous-chemin>/database/...` arrivent à l'API.
