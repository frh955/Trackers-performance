# Solar Tracker Performance Monitoring

**Projet personnel de démonstration — données entièrement simulées.**

Ce projet explore l'application de Python et Pandas à la surveillance de trackers photovoltaïques : contrôle qualité des séries temporelles, détection des écarts de consigne et des blocages persistants, calcul d'indicateurs de disponibilité et estimation des pertes énergétiques.

Il ne contient aucune donnée, méthode propriétaire ou code interne d'une entreprise. Les seuils sont des hypothèses pédagogiques, non validées sur une centrale réelle.

## Méthodologie

1. Contrôler le schéma, retirer les doublons strictement identiques et détecter les interruptions de transmission.
2. Reconstituer la grille temporelle à 15 minutes pour matérialiser les mesures absentes.
3. Aligner la météo par `merge_asof` (direction `backward`, tolérance de 3 min), sans utiliser de mesures futures.
4. Calculer l'écart de consigne et détecter les blocages à l'aide de `groupby`, `diff` et `rolling`.
5. Distinguer quatre états : opérationnel, défaut, inconnu et hors périmètre (stow, maintenance, faible irradiance).
6. Estimer les pertes pendant les défauts à partir de la médiane des puissances normalisées des équipements de référence opérationnels.
7. Restituer les KPI et l'énergie observée, avec des tests et des logs.

## Exemple de résultats

Sur trois trackers simulés pendant trois heures (12 créneaux par tracker) :

| Tracker | Couverture des mesures | Disponibilité observée | Défauts détectés (créneaux) | Pertes estimées (kWh) |
|---|---:|---:|---:|---:|
| T001 | 100 % | 100 % | 0 | — |
| T002 | 100 % | 63,64 % | 4 | 21,44 |
| T003 | 91,67 % | 100 % | 0 | — |

Le tracker T002 présente un blocage simulé. Le tracker T003 comporte un créneau absent et un angle manquant. Une mesure météo manquante rend aussi un créneau non évaluable. Une disponibilité observée de 100 % ne signifie donc pas que tous les créneaux sont opérationnels.

**Définitions :** couverture = créneaux reçus / créneaux attendus ; disponibilité observée = créneaux opérationnels / créneaux évaluables. Les états inconnus et hors périmètre sont comptés séparément. La perte est estimée uniquement si un défaut, une puissance réelle valide et une référence sont disponibles. Un tiret signifie « aucune estimation », pas nécessairement zéro perte.

## Démarrage rapide

Depuis la racine du dépôt, avec Python 3.10+ :

```bash
python -m pip install -r requirements.txt
python -m src.pipeline
python -m pytest -q
```

Le pipeline crée `outputs/measurements.csv` et `outputs/kpi.csv` ; les résultats sont régénérables et ne sont pas versionnés. Le notebook [solar_tracker_analysis.ipynb](notebooks/solar_tracker_analysis.ipynb) contient une présentation pas à pas et les résultats affichés.

## Organisation

```text
├── data/                     # Mesures synthétiques
├── notebooks/                # Analyse et restitution
├── src/
│   ├── data_quality.py       # Nettoyage, grille, jointure temporelle
│   ├── fault_detection.py    # Écarts et blocages
│   ├── performance.py        # Indicateurs et pertes
│   └── pipeline.py           # Orchestration locale et logs
├── tests/                    # Tests pytest
└── requirements.txt
```

## Hypothèses et limites

- Une seule centrale fictive, trois trackers connus au travers des données, pas de 15 minutes régulier et puissance supposée constante pendant chaque intervalle. Une vraie flotte nécessiterait un référentiel indépendant des trackers et un calendrier d'exploitation.
- `angle_theorique` représente ici une consigne de pilotage synthétique (et non l'angle solaire optimal brut).
- Les règles (écart > 5°, mouvement attendu > 1°, mouvement mesuré ≤ 0,1°, deux intervalles, irradiance ≥ 200 W/m²) sont illustratives. Le premier intervalle d'un blocage peut ne pas être détecté ; la règle ne reconstitue pas rétroactivement la durée du défaut.
- La puissance est simulée à l'échelle du tracker. En réalité, un onduleur peut agréger plusieurs trackers et une estimation spécifique est alors nécessaire.
- Les équipements de référence sont supposés comparables et une référence suffit pour la démonstration. Une application réelle devrait valider l'ombrage, la température, le type de panneaux, les modes de fonctionnement, la fraîcheur d'ingestion, les seuils et l'incertitude. Les écarts de puissance ne prouvent pas à eux seuls la causalité du défaut.
- Le pipeline s'exécute localement ; il n'a pas été déployé sur Databricks. Une évolution possible serait un Job planifié avec ingestion SCADA, contrôles de fraîcheur, tables Delta, tests CI et alerting.

## Technologies

Python · Pandas · pytest · Jupyter · logging
