"""Prévoir les ventes d'un jour, 7 jours à l'avance."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HORIZON = 7


def variables(totaux: pd.DataFrame) -> pd.DataFrame:
    """Seulement ce qu'on connaît 7 jours avant : le calendrier, la météo prévue et le passé."""
    if len(totaux) and len(totaux) != (totaux.index[-1] - totaux.index[0]).days + 1:
        raise ValueError("Il manque des jours dans les données")
    x = totaux[["pluie_prevue", "ferie"]].copy()
    for jour in range(7):
        x[f"jour_{jour}"] = (totaux.index.day_of_week == jour).astype(int)
    angle = 2 * np.pi * totaux.index.day_of_year / 365
    x["saison_sin"], x["saison_cos"] = np.sin(angle), np.cos(angle)
    connu = totaux["total"].shift(HORIZON)
    x["semaine_passee"] = connu
    x["moyenne_28_jours"] = connu.rolling(28).mean()
    x["meme_jour_4_semaines"] = sum(totaux["total"].shift(7 * i) for i in range(1, 5)) / 4
    return x


def modeles() -> dict:
    return {
        "Régression Ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "Arbres (gradient boosting)": HistGradientBoostingRegressor(
            max_iter=150, learning_rate=0.05, max_leaf_nodes=8, random_state=0
        ),
    }


def erreurs(vrai: pd.Series, prevu) -> dict:
    ecart = np.abs(np.asarray(vrai) - np.asarray(prevu))
    return {"erreur_moyenne": float(ecart.mean()), "erreur_pourcent": float((ecart / np.asarray(vrai)).mean() * 100)}


def previsions(x: pd.DataFrame, y: pd.Series, debut_test, fin_test) -> pd.DataFrame:
    """Entraîne sur le passé seulement. Le trou de 7 jours évite d'utiliser le futur."""
    limite = debut_test - pd.Timedelta(days=HORIZON)
    passe, futur = x.index <= limite, (x.index >= debut_test) & (x.index <= fin_test)
    resultat = pd.DataFrame({"Vrai": y[futur]})
    resultat["Référence : semaine passée"] = x.loc[futur, "semaine_passee"]
    resultat["Référence : même jour, 4 semaines"] = x.loc[futur, "meme_jour_4_semaines"]
    for nom, modele in modeles().items():
        resultat[nom] = modele.fit(x[passe], y[passe]).predict(x[futur])
    return resultat
