# Prévision des ventes d'un commerce

Prévoir les ventes de chaque jour, une semaine à l'avance, pour aider un petit commerce à commander et à planifier ses employés.

**Les données sont simulées.** Aucun vrai commerce n'est utilisé. Les résultats montrent la méthode, pas une performance réelle.

![Prévisions et ventes simulées sur 3 mois](resultats/prevision.png)

## Lancer le projet

Il faut Python 3.13 ou 3.14.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m ventes.principal
```

Sur Mac ou Linux, la deuxième ligne est `source .venv/bin/activate`. Le programme crée la base SQLite, entraîne les modèles et écrit les résultats dans `resultats/`.

## Résultats

Erreur moyenne sur les 3 derniers mois, jamais vus pendant l'entraînement ni pendant le choix du modèle.

| Méthode | Erreur par jour | Erreur en % |
|---|---|---|
| Référence : semaine passée | 214 $ | 10,9 % |
| Référence : même jour, moyenne de 4 semaines | 172 $ | 8,6 % |
| **Régression Ridge (choisie)** | **151 $** | **7,9 %** |
| Arbres (gradient boosting) | 161 $ | 8,2 % |

Le modèle fait environ 12 % d'erreur en dollars de moins que la meilleure référence simple. Le gain est réel mais modeste, et le modèle le plus simple gagne.

## Méthode

1. `donnees.py` simule 30 mois de ventes et les range dans deux tables SQL. Une requête calcule le total de chaque jour.
2. `modele.py` prépare les variables connues 7 jours avant : calendrier, météo prévue, ventes passées.
3. `principal.py` choisit le modèle sur 6 mois de validation, puis le mesure une fois sur les 3 mois de test.

Les tests vérifient qu'aucune information du futur n'entre dans le modèle.

## Limites

- Des données simulées sont plus régulières que la réalité.
- Le modèle donne un seul chiffre, sans marge d'erreur.
- Avec de vraies données, il faudrait ajouter les promotions et les événements locaux.

Projet développé avec l'aide d'outils d'IA.
