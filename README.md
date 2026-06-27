# Mini pipeline de données — Utilisateurs (JSONPlaceholder)

Ce dépôt contient un mini pipeline de données en deux parties :

1. **`pipeline.py`** — récupère les 10 utilisateurs de l'API publique
   [JSONPlaceholder](https://jsonplaceholder.typicode.com/users) et les insère dans
   une table `utilisateurs` (PostgreSQL ou MySQL).
2. **`analyse.ipynb`** — notebook Jupyter qui se connecte à cette base, exécute des
   requêtes SQL d'analyse et produit deux visualisations (diagramme en barres des
   extensions d'e-mail + carte interactive Folium des utilisateurs).

## Structure du dépôt

```
.
├── pipeline.py              # Script d'extraction API -> insertion BDD
├── analyse.ipynb             # Notebook d'analyse (requêtes SQL + visualisations)
├── requirements.txt          # Dépendances Python
├── .env.example               # Modèle de configuration de connexion à la BDD
├── data/
│   └── users.json            # Export local des données API (utilisé par le notebook
│                                pour récupérer les coordonnées géographiques, non
│                                stockées dans la table SQL)
├── images/
│   ├── extensions_email.png            # Diagramme en barres généré
│   ├── carte_utilisateurs_apercu.png    # Aperçu statique de la carte
│   └── screenshot_table_utilisateurs.png
├── carte_utilisateurs.html   # Carte interactive Folium (générée par le notebook)
└── rapport.pdf               # Rapport de synthèse (2-3 pages)
```

## Prérequis

- Python 3.10+
- Une instance PostgreSQL **ou** MySQL accessible

## Installation

```bash
python -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Éditer .env avec les identifiants de votre base de données
```

## Partie 1 — Exécuter le pipeline

```bash
python pipeline.py
```

Le script :
1. Appelle `GET https://jsonplaceholder.typicode.com/users`.
2. Crée la table `utilisateurs` si elle n'existe pas (`id`, `nom`, `email`, `ville`).
3. Insère (ou met à jour, via `UPSERT`) les 10 utilisateurs.

Le script est conçu pour fonctionner avec **PostgreSQL** (par défaut, via `psycopg2`)
ou **MySQL** (en mettant `DB_ENGINE=mysql` dans `.env` et en installant
`mysql-connector-python`).

## Partie 2 — Exécuter le notebook d'analyse

```bash
jupyter notebook analyse.ipynb
```

Le notebook :
- Affiche le nombre total d'utilisateurs (`SELECT COUNT(*) ...`).
- Affiche les utilisateurs dont l'e-mail se termine par `.net` ou `.biz`.
- Génère un diagramme en barres du nombre d'utilisateurs par extension d'e-mail.
- Génère une carte interactive Folium avec un marqueur (nom + ville) par utilisateur,
  sauvegardée dans `carte_utilisateurs.html`.

## Notes

- Les coordonnées géographiques (`address.geo`) ne font pas partie du schéma demandé
  pour la table SQL (`id`, `nom`, `email`, `ville`) ; elles sont donc relues depuis
  `data/users.json` (export local des données de l'API) au moment de construire la
  carte, plutôt que stockées en base.
- Le pipeline est idempotent : relancer `pipeline.py` plusieurs fois ne crée pas de
  doublons (utilisation d'un `UPSERT` sur la clé primaire `id`).
