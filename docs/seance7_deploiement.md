# PathForge AI - Seance 7 : Deploiement en production

## Architecture

- FastAPI : backend asynchrone, SSE et API REST.
- Qdrant 1.9.0 : recherche vectorielle.
- PostgreSQL 16 : persistance des conversations.
- Ollama 0.40.22 : generation avec Gemma2:2b.
- BGE-M3 : encodage semantique, 1024 dimensions.
- MiniLM : reranking.
- Next.js : integration frontend en cours.

## Donnees

- 3039 documents ESCO v1.2.1.
- 5182 chunks.
- Distance Cosine.
- Restauration automatique du snapshot via qdrant-init.
- Volumes de production distincts du developpement.
- Reutilisation de 4.015 Go de fichiers de modeles locaux.

## Conteneurisation

- Dockerfile multi-stage.
- Python 3.11 Slim.
- PyTorch 2.15.0+cpu.
- Utilisateur non-root UID 10001.
- Corpus et modeles externalises.
- Secrets exclus de l'image.
- Healthchecks et dependances entre services.

## Preparation locale

Configurer le fichier .env a partir de .env.example
avec un mot de passe PostgreSQL local.

Les caches Hugging Face de BGE-M3 et MiniLM,
ainsi que le modele Ollama gemma2:2b doivent
etre disponibles localement avant la preparation.

Preparer les donnees avec :

```powershell
python deploy/prepare_assets.py --archive "CHEMIN_ARCHIVE_ESCO.zip"
```

Demarrer le backend de production :

```powershell
docker compose -f docker-compose.prod.yml up --build -d
```

Verifier les services :

```powershell
docker compose -f docker-compose.prod.yml ps -a
```

Le service qdrant-init doit terminer avec un code 0.

Swagger : http://localhost:8000/docs

Health : http://localhost:8000/health

## Validation fonctionnelle

Resultat : 5/5 controles reussis.

| Controle | Resultat |
|---|---|
| Healthcheck | PASSED |
| Source ESCO integrale | PASSED |
| Skill Gap | PASSED |
| Streaming SSE reel | PASSED |
| Persistance PostgreSQL | PASSED |

## Mesures observees

| Metrique | Valeur |
|---|---:|
| TTFT E2E | 123287.98 ms |
| Latence E2E | 152524.81 ms |
| Evenements token SSE | 116 |
| RAM apres generation | 3.44 Gio |
| Taille via Docker image inspect | 479.11 MB |
| Taille affichee via Docker image ls | 2.21 GB |

## Limites

Les mesures proviennent d'un scenario controle unique
avec deux chunks du metier Data Analyst.

Elles ne constituent pas un benchmark general de
precision, de charge ou de latence.

Le TTFT et la taille de l'image ne satisfont pas
les objectifs du cahier des charges.

Les evenements SSE token ne correspondent pas
necessairement au nombre de tokens du LLM.

La consommation RAM est un instantane apres
generation, et non un pic de consommation.

L'integration frontend et sa validation restent
a finaliser.

## Preuves experimentales

- data/benchmark/session7_production_e2e.json
- data/benchmark/session7_resource_snapshot.json
- deploy/validate_production.py

Pour reproduire le scenario :

```powershell
python -u deploy/validate_production.py
```

## Experimentation de prechargement du LLM

Une seconde requete identique a ete executee apres
prechargement de Gemma2:2b en memoire.

| Metrique | Reference | Modele precharge |
|---|---:|---:|
| TTFT E2E (ms) | 123287.98 | 180598.90 |
| Latence E2E (ms) | 152524.81 | 290065.26 |

Le prechargement a fonctionne mais aucun gain de
latence n'a ete observe dans cette comparaison.

Les sources ESCO et la persistance sont restees
fonctionnelles.

L'experience ne permet pas d'isoler la cause de
la degradation, ni de conclure sur les performances
generales du prechargement.

Aucune modification permanente du modele ou du
pipeline RAG n'a ete retenue.

Preuve : data/benchmark/session7_warm_e2e.json


## Optimisation finale de la latence

### Mesures reelles du 26 decembre 2026

| Configuration | TTFT (ms) | Latence totale (ms) |
|---|---:|---:|
| Reference historique | 123287.98 | 152524.81 |
| Prompt optimise, modele a froid | 67068.33 | 75807.72 |
| Prompt optimise, modele precharge | 28677.73 | 38440.38 |

- Reduction des tokens du prompt : 39.80%.
- Retrieval mesure a chaud : 1163.42 ms.
- Calcul direct du Skill Gap : 34.02 ms.
- Conservation des deux chunks ESCO de reference.
- Modele Gemma2:2b execute sur CPU.
- Conservation du modele en memoire pendant 30 minutes par defaut.

### Methode et limites

Les mesures correspondent a une question Data Analyst
avec deux chunks ESCO et ne constituent pas un test
general de charge.

Les comparaisons historiques ne sont pas parfaitement
controlees. Les performances dependent notamment de
la disponibilite du CPU et de l'etat du modele.

Le Skill Gap utilise les competences ESCO structurees.
Il ne remplace pas le pipeline Hybrid RAG pour les
questions complexes.

Une mesure intermediaire a ete realisee sur un ancien
conteneur et ne doit pas etre presentee comme une
mesure de la version optimisee.

L'objectif initial de latence de 800 ms reste non atteint.
Le seuil de trois secondes de la grille de soutenance
concerne l'execution des tests Pytest.

### Preuves

- data/benchmark/verified_optimization_20261226-224542.json
- data/benchmark/warm_structured_performance_20261226-225122.json
