# TP 2 : Déploiement (FastAPI & Docker), monitoring de data drift et CI/CD

**Auteur :** KRAIMIA Ilef — EIL Côte d'Opale, Ing 3 Informatique (Parcours IA) — Module MLOps

Ce TP industrialise le modèle `churn-predictor@production` du TP 1 :
MLflow Registry → export de l'artefact → API FastAPI → conteneur Docker → monitoring (Evidently) et CI/CD (GitHub Actions).

## Résultats obtenus

| Vérification | Résultat |
|---|---|
| API : `POST /predict` (client à risque) | 200, `churn_prediction = 1`, `risque = "Eleve"` |
| API : facture négative | 422 (validation Pydantic) |
| Conteneur `churn-api:v1` (port 8080) | `/health` : `model_loaded = true` ; client fidèle : `churn_prediction = 0`, `"Faible"` |
| Dérive des données | Dataset Drift détecté, 2 variables sur 4 |
| `pytest -v` | 3 tests réussis |
| GitHub Actions | Pipeline au vert (tests Pytest sous Python 3.9 + build Docker) |

![Réponse 200](images_tp2/predict_200.png)
![Réponse 422](images_tp2/predict_422.png)
![Conteneur Docker](images_tp2/docker_curl_predict.png)

## Questions de synthèse

### 1. Architecture de serving

**Rôle de la validation Pydantic avant `model.predict()`.** Le schéma `ClientFeatures` est un contrat d'interface : types, bornes (ancienneté 0–120, facture > 0 et ≤ 500, appels SAV 0–50) et valeurs autorisées (`Mensuel`, `Un_an`, `Deux_ans`) sont vérifiés avant tout calcul. Une requête invalide est rejetée avec un code **422** et un message précis, au lieu de provoquer une erreur interne ou une prédiction absurde. Cela protège le modèle (entraîné sur une plage de valeurs précise), évite un calcul inutile et documente l'API automatiquement (Swagger).

**Pourquoi séparer `models/production_model` de `mlruns/`.**
- `mlruns/` stocke des chemins absolus de la machine de développement (`file:///C:/...`) qui n'existent pas dans un conteneur Linux : le chargement échouerait (`"model_loaded": false`).
- `mlruns/` contient tout l'historique des expériences (runs, artefacts, graphiques) : l'embarquer alourdirait l'image et mélangerait expérimentation et production.
- Le dossier exporté est un artefact figé et auto-suffisant : seul le modèle validé est livré, l'image est reproductible et le modèle déployé est identifié sans ambiguïté (il est versionné dans Git).

### 2. Analyse du data drift

D'après `drift_report.html`, deux variables ont dérivé significativement :

| Variable | Type | Dérive | Test statistique | Score |
|---|---|---|---|---|
| `facture_mensuelle` | numérique | **Détectée** | Wasserstein distance (normed) | 1.091 |
| `type_contrat` | catégorielle | **Détectée** | Jensen-Shannon distance | 0.217 |
| `appels_sav` | numérique | Non | Wasserstein distance (normed) | 0.034 |
| `anciennete_mois` | numérique | Non | Wasserstein distance (normed) | 0.031 |

Les variables numériques sont comparées avec la **distance de Wasserstein normalisée**, la variable catégorielle avec la **distance de Jensen-Shannon**. Le commentaire du script cite Kolmogorov-Smirnov et Chi2 : selon la documentation d'Evidently, ces tests sont ceux utilisés pour de petits échantillons, alors que l'outil passe aux distances de Wasserstein et de Jensen-Shannon quand le jeu de référence dépasse 1000 observations (ici 1500 lignes). Une colonne est en dérive quand la distance dépasse un seuil (0.1 par défaut) ; le jeu de données est en dérive quand au moins 50 % des colonnes dérivent (2 sur 4 ici).

### 3. Boucle de rétroaction (Continuous Training)

1. **Exposer le résultat** : à la fin de `src/monitor.py`, écrire `drift=true` ou `drift=false` dans le fichier `$GITHUB_OUTPUT` (ou renvoyer un code de sortie non nul en cas de dérive).
2. **Planifier le monitoring** : un workflow GitHub Actions déclenché par `schedule` (cron) ou `workflow_dispatch` récupère les données de production (`dvc pull` depuis un stockage distant accessible, type S3/GCS) puis exécute `monitor.py`.
3. **Déclencher le ré-entraînement** : un second job, conditionné par `needs.monitor.outputs.drift == 'true'`, lance `python src/train.py` sur les nouvelles données versionnées avec DVC, ce qui crée un nouveau run MLflow.
4. **Valider avant de promouvoir** : comparer les métriques du nouveau modèle à celles de la version en production ; si elles sont meilleures, enregistrer une nouvelle version et déplacer l'alias `production`, ou ouvrir une pull request pour validation humaine.
5. **Redéployer** : le push du nouvel artefact relance le pipeline CI (tests, build de l'image Docker), puis le déploiement.

```yaml
jobs:
  monitor:
    outputs:
      drift: ${{ steps.check.outputs.drift }}
    steps:
      - id: check
        run: python src/monitor.py
  retrain:
    needs: monitor
    if: needs.monitor.outputs.drift == 'true'
    steps:
      - run: python src/train.py
```

### 4. Preuves de validation

**Rapport `drift_report.html`** (Dataset Drift détecté, 2 colonnes sur 4) :

![Résumé du rapport de dérive](images_tp2/drift_report_resume.png)
![Tableau par variable](images_tp2/drift_report_tableau.png)

**Onglet Actions du dépôt GitHub** (pipeline réussi : installation des dépendances, Pytest, build Docker) :

![Runs GitHub Actions](images_tp2/actions_runs.png)
![Étapes du pipeline au vert](images_tp2/actions_pipeline_vert.png)
