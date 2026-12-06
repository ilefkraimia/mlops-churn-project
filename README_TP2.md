# TP 2 : API, Docker, suivi de la dérive et CI/CD

**KRAIMIA Ilef** — EIL Côte d'Opale, Ing 3 Informatique (Parcours IA) — MLOps

Dans ce TP, j'ai pris le modèle `churn-predictor` du TP 1 et je l'ai rendu utilisable : une API FastAPI, un conteneur Docker, un suivi de la dérive des données avec Evidently et un pipeline de tests sur GitHub Actions.

## Ce que j'ai obtenu

- **API** : un client à risque donne `churn_prediction = 1` (code 200), une facture négative est refusée (code 422).
- **Docker** : l'image `churn-api:v1` tourne sur le port 8080 et `/health` indique que le modèle est chargé.
- **Dérive** : le rapport Evidently détecte une dérive sur 2 variables sur 4.
- **Tests** : `pytest -v` passe les 3 tests, et le pipeline GitHub Actions est au vert.

![Réponse 200](images_tp2/predict_200.png)
![Réponse 422](images_tp2/predict_422.png)

## Questions de synthèse

### 1. Architecture de serving

**Rôle de Pydantic.** Il vérifie les données avant qu'elles arrivent au modèle : types corrects, valeurs raisonnables (par exemple une facture positive) et type de contrat connu. Sinon, l'API répond par une erreur 422. Cela évite des prédictions absurdes et protège le modèle.

**Pourquoi exporter le modèle hors de `mlruns/`.** Le dossier `mlruns/` contient des chemins propres à mon ordinateur Windows, qui n'existent pas dans le conteneur Linux : le modèle ne pourrait pas se charger. Il contient aussi tout l'historique des essais, ce qui alourdirait l'image. Le dossier `models/production_model` contient seulement le modèle validé et fonctionne partout.

### 2. Analyse du data drift

Le rapport montre une dérive sur **deux variables** : `facture_mensuelle` et `type_contrat`. Les deux autres (`appels_sav` et `anciennete_mois`) restent stables.

Pour les variables numériques, Evidently a utilisé la **distance de Wasserstein** ; pour la variable catégorielle (`type_contrat`), la **distance de Jensen-Shannon**. Le sujet parle de Kolmogorov-Smirnov et de Chi2 : Evidently choisit le test selon la taille des données, et sur mes 1500 lignes, il a pris ces deux autres tests.

### 3. Boucle de rétroaction (Continuous Training)

1. `monitor.py` transmet à GitHub Actions son résultat : dérive détectée, oui ou non.
2. Un workflow planifié (par exemple chaque semaine) lance ce script sur les nouvelles données.
3. Si la dérive est vraie, un second job lance `src/train.py` pour ré-entraîner le modèle.
4. On compare le nouveau modèle à l'ancien ; s'il est meilleur, il remplace celui en production.
5. Le pipeline refait les tests et reconstruit l'image Docker.

### 4. Preuves de validation

**Rapport `drift_report.html`** :

![Résumé du rapport de dérive](images_tp2/drift_report_resume.png)
![Détail par variable](images_tp2/drift_report_tableau.png)

**Onglet Actions du dépôt GitHub (pipeline au vert)** :

![Onglet Actions](images_tp2/actions_runs.png)
![Étapes du pipeline](images_tp2/actions_pipeline_vert.png)
