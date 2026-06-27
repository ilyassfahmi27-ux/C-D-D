#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline.py
-----------
Mini pipeline de données : récupère les 10 utilisateurs exposés par l'API
publique JSONPlaceholder (https://jsonplaceholder.typicode.com/users) et les
insère dans une table `utilisateurs` d'une base de données relationnelle
(PostgreSQL ou MySQL).

Champs insérés :
    - id     : clé primaire (id de l'utilisateur dans l'API)
    - nom    : champ "name" de l'API
    - email  : champ "email" de l'API
    - ville  : champ "address.city" de l'API

Configuration :
    Toute la configuration se fait via des variables d'environnement
    (voir le fichier .env.example fourni). Cela évite de mettre en dur
    des identifiants de connexion dans le code.

Utilisation :
    $ pip install -r requirements.txt
    $ cp .env.example .env   # puis éditer les valeurs
    $ python pipeline.py
"""

import os
import sys
import logging
from typing import Any, Dict, List

import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv est optionnel : si absent, on utilise simplement
    # les variables d'environnement déjà présentes dans le système.
    pass

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

API_URL = "https://jsonplaceholder.typicode.com/users"

# Type de base cible : "postgresql" (par défaut) ou "mysql"
DB_ENGINE = os.getenv("DB_ENGINE", "postgresql").lower()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432" if DB_ENGINE == "postgresql" else "3306"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "dbname": os.getenv("DB_NAME", "pipeline_db"),
}


# ---------------------------------------------------------------------------
# 1. Extraction : récupération des données depuis l'API
# ---------------------------------------------------------------------------
def fetch_users(api_url: str = API_URL) -> List[Dict[str, Any]]:
    """Récupère la liste des utilisateurs depuis l'API JSONPlaceholder."""
    logger.info("Récupération des utilisateurs depuis %s ...", api_url)
    response = requests.get(api_url, timeout=10)
    response.raise_for_status()
    users = response.json()
    logger.info("%d utilisateurs récupérés.", len(users))
    return users


def transform_user(user: Dict[str, Any]) -> Dict[str, Any]:
    """Extrait uniquement les champs utiles (id, nom, email, ville)."""
    return {
        "id": user["id"],
        "nom": user["name"],
        "email": user["email"],
        "ville": user.get("address", {}).get("city"),
    }


# ---------------------------------------------------------------------------
# 2. Connexion à la base de données (PostgreSQL ou MySQL)
# ---------------------------------------------------------------------------
def get_connection():
    """Ouvre une connexion vers la base configurée (Postgres ou MySQL)."""
    if DB_ENGINE == "postgresql":
        import psycopg2
        conn = psycopg2.connect(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            dbname=DB_CONFIG["dbname"],
        )
    elif DB_ENGINE == "mysql":
        import mysql.connector
        conn = mysql.connector.connect(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["dbname"],
        )
    else:
        raise ValueError(f"DB_ENGINE inconnu : {DB_ENGINE} (attendu 'postgresql' ou 'mysql')")
    return conn


def create_table(conn) -> None:
    """Crée la table `utilisateurs` si elle n'existe pas déjà."""
    if DB_ENGINE == "postgresql":
        ddl = """
        CREATE TABLE IF NOT EXISTS utilisateurs (
            id     INTEGER PRIMARY KEY,
            nom    VARCHAR(255) NOT NULL,
            email  VARCHAR(255) NOT NULL,
            ville  VARCHAR(255)
        );
        """
    else:  # mysql
        ddl = """
        CREATE TABLE IF NOT EXISTS utilisateurs (
            id     INT PRIMARY KEY,
            nom    VARCHAR(255) NOT NULL,
            email  VARCHAR(255) NOT NULL,
            ville  VARCHAR(255)
        ) ENGINE=InnoDB;
        """
    cur = conn.cursor()
    cur.execute(ddl)
    conn.commit()
    cur.close()
    logger.info("Table `utilisateurs` prête.")


# ---------------------------------------------------------------------------
# 3. Chargement : insertion (upsert) des utilisateurs dans la base
# ---------------------------------------------------------------------------
def upsert_users(conn, users: List[Dict[str, Any]]) -> None:
    """Insère les utilisateurs ; met à jour la ligne si l'id existe déjà
    (idempotent : on peut relancer le script sans dupliquer les lignes)."""
    if DB_ENGINE == "postgresql":
        query = """
        INSERT INTO utilisateurs (id, nom, email, ville)
        VALUES (%(id)s, %(nom)s, %(email)s, %(ville)s)
        ON CONFLICT (id) DO UPDATE
            SET nom = EXCLUDED.nom,
                email = EXCLUDED.email,
                ville = EXCLUDED.ville;
        """
    else:  # mysql
        query = """
        INSERT INTO utilisateurs (id, nom, email, ville)
        VALUES (%(id)s, %(nom)s, %(email)s, %(ville)s)
        ON DUPLICATE KEY UPDATE
            nom = VALUES(nom),
            email = VALUES(email),
            ville = VALUES(ville);
        """
    cur = conn.cursor()
    for user in users:
        cur.execute(query, transform_user(user))
    conn.commit()
    cur.close()
    logger.info("%d utilisateurs insérés/mis à jour dans la table `utilisateurs`.", len(users))


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------
def main() -> None:
    try:
        users = fetch_users()
    except requests.RequestException as exc:
        logger.error("Échec de la récupération des données API : %s", exc)
        sys.exit(1)

    try:
        conn = get_connection()
    except Exception as exc:
        logger.error("Impossible de se connecter à la base de données : %s", exc)
        sys.exit(1)

    try:
        create_table(conn)
        upsert_users(conn, users)
    finally:
        conn.close()

    logger.info("Pipeline terminé avec succès.")


if __name__ == "__main__":
    main()
