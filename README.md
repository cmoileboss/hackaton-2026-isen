# Hackaton 2026 Isen - Les Petits Pédestres  

Projet du groupe Les Petits Pédestres pour le hackaton du 10 décembre 2026.

## Installation

```
py -3.10.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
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