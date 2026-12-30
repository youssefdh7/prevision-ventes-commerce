"""Lancer tout le projet : python -m ventes.principal"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from ventes.donnees import creer_base, lire_totaux
from ventes.modele import erreurs, previsions, variables

RACINE = Path(__file__).resolve().parent.parent
MOIS_TEST = 3
MOIS_VALIDATION = 6


def main() -> dict:
    base = RACINE / "commerce.db"
    creer_base(base)
    totaux = lire_totaux(base)
    x = variables(totaux).dropna()
    y = totaux.loc[x.index, "total"]

    # Les 3 derniers mois restent cachés. Le modèle est choisi sur les 6 mois d'avant, un mois à la fois.
    debut_test = x.index[-1] + pd.Timedelta(days=1) - pd.DateOffset(months=MOIS_TEST)
    blocs = []
    for i in range(MOIS_VALIDATION, 0, -1):
        debut = debut_test - pd.DateOffset(months=i)
        blocs.append(previsions(x, y, debut, debut + pd.DateOffset(months=1) - pd.Timedelta(days=1)))
    validation = pd.concat(blocs)
    noms = [c for c in validation if c != "Vrai"]
    scores_validation = {n: erreurs(validation["Vrai"], validation[n]) for n in noms}
    choisi = min((n for n in noms if not n.startswith("Référence")), key=lambda n: scores_validation[n]["erreur_moyenne"])

    test = previsions(x, y, debut_test, x.index[-1])
    scores_test = {n: erreurs(test["Vrai"], test[n]) for n in noms}
    bilan = {"choisi_sur_validation": choisi, "validation": scores_validation, "test": scores_test}

    sortie = RACINE / "resultats"
    sortie.mkdir(exist_ok=True)
    (sortie / "bilan.json").write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    fig, axe = plt.subplots(figsize=(10, 4.5), layout="constrained")
    axe.plot(test.index, test["Vrai"], color="#4a5557", lw=1.4, label="Ventes simulées")
    axe.plot(test.index, test[choisi], color="#c2410c", lw=2, label=f"Prévision, {choisi}")
    axe.set_title("Prévision des ventes 7 jours à l'avance (données simulées)", loc="left", fontweight="bold")
    axe.set_ylabel("Ventes par jour ($)")
    axe.set_ylim(bottom=0)
    axe.spines[["top", "right"]].set_visible(False)
    axe.legend(frameon=False, loc="lower right")
    fig.savefig(sortie / "prevision.png", dpi=150)
    plt.close(fig)

    for periode in ("validation", "test"):
        print(periode)
        for nom, e in bilan[periode].items():
            print(f"  {nom} : {e['erreur_moyenne']:.0f} $ par jour, {e['erreur_pourcent']:.1f} %")
    print("Modèle choisi :", choisi)
    return bilan


if __name__ == "__main__":
    main()
