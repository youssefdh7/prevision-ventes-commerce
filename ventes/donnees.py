"""Créer des données simulées et les ranger dans une base SQLite.

Les ventes sont FICTIVES. Elles imitent un petit commerce : plus de clients la fin de
semaine et l'été, moins quand il pleut, et une part de hasard.
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

SCHEMA = """
DROP TABLE IF EXISTS ventes;
DROP TABLE IF EXISTS jours;
CREATE TABLE jours (
    date TEXT PRIMARY KEY,
    pluie_prevue INTEGER NOT NULL CHECK (pluie_prevue IN (0, 1)),
    ferie INTEGER NOT NULL CHECK (ferie IN (0, 1))
);
CREATE TABLE ventes (
    date TEXT NOT NULL REFERENCES jours(date),
    categorie TEXT NOT NULL,
    montant REAL NOT NULL CHECK (montant >= 0),
    PRIMARY KEY (date, categorie)
);
"""
PARTS = {"boissons": 0.35, "collations": 0.25, "repas": 0.25, "autres": 0.15}
FERIES = {"01-01", "06-24", "07-01", "12-25"}


def simuler(debut="2024-01-01", fin="2026-06-30", graine=7) -> tuple[pd.DataFrame, pd.DataFrame]:
    hasard = np.random.default_rng(graine)
    dates = pd.date_range(debut, fin)
    n = len(dates)
    semaine = np.array([0.92, 0.90, 0.94, 1.00, 1.18, 1.25, 1.05])[dates.day_of_week]
    saison = 1 + 0.22 * np.cos(2 * np.pi * (dates.day_of_year - 200) / 365)
    tendance = 1 + 0.10 * np.arange(n) / 365
    pluie = hasard.random(n) < 0.3
    # La météo prévue une semaine avant se trompe 1 jour sur 4.
    pluie_prevue = np.where(hasard.random(n) < 0.25, ~pluie, pluie)
    ferie = np.isin(dates.strftime("%m-%d"), list(FERIES))
    total = 1500 * semaine * saison * tendance * np.where(pluie, 0.86, 1) * np.where(ferie, 0.7, 1)
    total = total * hasard.normal(1, 0.07, n).clip(0.6, 1.4)
    texte = dates.strftime("%Y-%m-%d")
    jours = pd.DataFrame({"date": texte, "pluie_prevue": pluie_prevue.astype(int), "ferie": ferie.astype(int)})
    ventes = pd.concat(
        pd.DataFrame({"date": texte, "categorie": c, "montant": np.round(total * part, 2)}) for c, part in PARTS.items()
    )
    return jours, ventes


def creer_base(chemin: Path) -> None:
    jours, ventes = simuler()
    connexion = sqlite3.connect(chemin)
    try:
        connexion.executescript(SCHEMA)
        jours.to_sql("jours", connexion, if_exists="append", index=False)
        ventes.to_sql("ventes", connexion, if_exists="append", index=False)
        connexion.commit()
    finally:
        connexion.close()


def lire_totaux(chemin: Path) -> pd.DataFrame:
    """Le total de chaque jour, calculé en SQL."""
    connexion = sqlite3.connect(chemin)
    try:
        return pd.read_sql(
            """
            SELECT j.date, j.pluie_prevue, j.ferie, SUM(v.montant) AS total
            FROM jours AS j
            JOIN ventes AS v ON v.date = j.date
            GROUP BY j.date
            ORDER BY j.date
            """,
            connexion,
            parse_dates=["date"],
        ).set_index("date")
    finally:
        connexion.close()
