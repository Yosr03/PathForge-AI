# PathForge AI

<!-- FINAL_VALIDATION_START -->

## Validation finale du projet — 27 décembre 2026

### Périmètre opérationnel

PathForge AI accompagne les étudiants dans leur orientation
professionnelle à partir de leurs compétences, formations,
projets, expériences et ambitions déclarés.

La version finale utilise le référentiel réel ESCO v1.2.1 :

- 3 039 métiers uniques.
- 5 182 chunks documentaires.
- Embeddings BGE-M3 de dimension 1024.
- Recherche hybride Qdrant et BM25 en parallèle.
- Fusion RRF avec k = 60.
- Reranking MiniLM et sélection des cinq meilleurs chunks.
- Génération locale via Ollama et Gemma2:2b.
- Backend FastAPI asynchrone et streaming SSE.
- Frontend Next.js conteneurisé.
- Authentification et historique privé dans PostgreSQL.
- Mode invité sans persistance des conversations.
- Analyse des compétences et parcours de progression.
- Citations interactives et consultation des sources originales.
- Télémétrie issue des mesures réelles du système.

Le corpus documentaire original reste en anglais.
La traduction interne de la requête permet la recherche
à partir de questions en français.

Un glossaire local partiel couvre 37 métiers et 77 compétences.
Les correspondances bilingues sont exactes et ne créditent
pas automatiquement les compétences inconnues.

Les traductions de présentation ne constituent pas
une traduction officielle intégrale du référentiel ESCO.

### Résultats réels

| Indicateur | Résultat | Objectif |
|---|---:|---|
| Pytest | 306 réussis, 0 échec | Atteint |
| Couverture | 80,97 % | >= 80 % : atteint |
| Ruff | 0 erreur | Atteint |
| Mypy | 0 erreur sur 40 fichiers | Atteint |
| Validation fonctionnelle réelle | 22/22 | Atteint |
| Authentification et isolation | 32/32 | Atteint |
| Faithfulness | 1,0000 | >= 0,85 : atteint |
| Answer Relevancy | 0,5907 | >= 0,80 : non atteint |
| Context Recall | 1,0000 | >= 0,80 : atteint |
| Hit@5 bilingue | 3/3 profils | Échantillon limité |

Les métriques Ragas concernent trois réponses réellement
générées par le pipeline bilingue avec cinq chunks.
Gemma2:2b est utilisé comme juge local, ce qui limite
l'indépendance de cette évaluation.

### Performances observées

| Mesure | Valeur |
|---|---:|
| Analyse des compétences en anglais | 24,47 ms |
| Analyse des compétences en français | 9,75 ms |
| RAG bilingue complet, moyenne de trois profils | 100,26 s |
| Suite Pytest avec couverture | 21,06 s |

L'analyse structurée des compétences ne nécessite
pas de génération LLM.

La génération conversationnelle reste significativement
plus lente sur Intel Core i7-7500U avec exécution CPU.

La réduction du contexte de génération a été expérimentée.
Elle a entraîné la perte d'une citation sur trois profils.
La configuration précédente a été restaurée afin de
privilégier la qualité documentaire.

Les mesures ponctuelles ne constituent pas une garantie
de performance générale.

### Limites et périmètre non réalisé

- Le seuil de pertinence Answer Relevancy reste non atteint.
- La génération réelle ne respecte pas les objectifs
  de latence du cours.
- La suite complète ne satisfait pas le seuil de trois
  secondes dans les mesures locales disponibles.
- Le backend dépasse l'objectif de taille de 350 Mo.
- Le reranker MiniLM remplace le modèle BGE proposé
  dans le cours afin de limiter les ressources CPU.
- Le corpus d'offres d'emploi, le parsing automatique
  de CV et GraphRAG restent des perspectives.
- Kubernetes est une option d'excellence et ne fait
  pas partie du déploiement retenu.
- La couverture linguistique du glossaire reste partielle.

Les compétences déclarées ne constituent pas une
certification professionnelle. Les scores documentaires
ne représentent pas une probabilité de réussite.

### Traçabilité

- `data/benchmark/session7_final_functional.json`
- `data/benchmark/session7_auth_isolation.json`
- `data/benchmark/session7_final_rag_fr_translated.json`
- `data/benchmark/session7_final_ragas_metrics.json`

Le dernier état de la CI doit être vérifié après
publication de cette version sur GitHub.

<!-- FINAL_VALIDATION_END -->

---

## Historique des séances et évolution du projet

Les sections suivantes retracent les travaux successifs et peuvent contenir des états historiques.

### Transformez vos compétences en parcours professionnel

**PathForge AI** est une plateforme intelligente d'orientation professionnelle destinée aux étudiants.

Elle vise à analyser les compétences documentées par les CV, les projets et les expériences académiques, puis à les comparer aux exigences des métiers afin de proposer des **recommandations personnalisées, explicables et sourcées**.

Le projet repose sur une architecture cible **Hybrid RAG + GraphRAG + LLM**, développée progressivement.

---

## 1. Problématique

Les étudiants acquièrent de nombreuses compétences pendant leurs formations, stages et projets académiques.

Cependant, ils disposent rarement d'une vision claire de l'adéquation entre leurs compétences et les exigences réelles des métiers.

Les approches classiques de rapprochement entre profils et métiers ne tiennent pas toujours compte des preuves issues des projets, des compétences transférables ni des relations entre métiers et compétences.

**Comment relier les compétences documentées d'un étudiant aux exigences professionnelles d'un métier, tout en justifiant les recommandations proposées ?**

## 2. Notre solution

PathForge AI vise à développer un assistant intelligent capable de :

1. Analyser un CV, des projets et des expériences académiques.
2. Extraire les compétences, expériences et formations de l'étudiant.
3. Identifier les métiers correspondant à son profil.
4. Retrouver les compétences essentielles et optionnelles exigées.
5. Comparer les compétences acquises et les compétences attendues.
6. Identifier les écarts de compétences (*Skill Gap Analysis*).
7. Générer un parcours d'apprentissage personnalisé (*Learning Roadmap*).
8. Justifier les recommandations à partir de sources identifiables.

La plateforme accompagne l'étudiant dans son orientation, sans prétendre certifier automatiquement ses compétences.

## 3. Architecture generale

### 3.1 Architecture operationnelle - Seance 3
<img width="825" height="610" alt="image" src="https://github.com/user-attachments/assets/e52796d4-0701-439c-9d93-978322971d13" />

```mermaid
flowchart TD
    A["ESCO v1.2.1 - 3039 metiers"] --> B["Nettoyage et chunking 256/32"]
    B --> C["BGE-M3 - 1024 dimensions"]
    C --> D["Qdrant - 5182 chunks"]
    A --> CORPUS["Corpus documentaire ESCO"]
    U["Profil etudiant / Question"] --> M1
    U --> C1

    subgraph METIER["Moteur metier"]
        M1["Dense - 300 chunks vers 20 metiers"]
        M2["BM25 sur les metiers"]
        M3["RRF - k = 60"]
        M4["CrossEncoder - Top 5 metiers"]
        M1 --> M3
        M2 --> M3
        M3 --> M4
    end

    subgraph CHUNK["Moteur chunk"]
        C1["Dense - Top 20 chunks"]
        C2["BM25 - Top 20 chunks"]
        C3["RRF - k = 60"]
        C4["CrossEncoder - Top 5 chunks"]
        C1 --> C3
        C2 --> C3
        C3 --> C4
    end

    U --> M2
    U --> C2
    D --> M1
    D --> C1
    D --> C2
    CORPUS --> M2
    M4 --> L["Ollama - Gemma 2B"]
    L --> R["Recommandation metier"]
    C4 --> P["PoC et Flash-Audit"]
    R -.-> EV["Evaluation Ragas"]
    M4 -.-> BM["Hit@5 - MRR - Latence"]

    classDef storage fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef retrieval fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef generation fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef evaluation fill:#ede9fe,stroke:#7c3aed,color:#4c1d95

    class A,B,C,D,CORPUS storage
    class M1,M2,M3,M4,C1,C2,C3,C4 retrieval
    class L,R,P generation
    class EV,BM evaluation
```

Les deux moteurs executent Dense et BM25 en parallele.

- Moteur metier : classement des metiers distincts,
  generation LLM et evaluation Ragas.
- Moteur chunk : classement des extraits et demonstration
  du PoC demande pour la seance 3.

Les deux moteurs utilisent RRF avec k = 60 et un
CrossEncoder MiniLM pour reclasser les 20 candidats
et selectionner les cinq meilleurs resultats.

### 3.2 Architecture cible - Vision finale

```mermaid
flowchart TD
    A["ESCO"] --> D["Extraction et normalisation"]
    B["Offres emploi - prevu"] --> D
    C["CV et projets - prevu"] --> D
    D --> E["Qdrant"]
    D --> F["Neo4j - graphe prevu"]

    U["Etudiant"] --> R["React - prevu"]
    R <--> API["FastAPI - operationnel"]
    API --> G["Hybrid RAG"]
    API --> H["Graph Retrieval - prevu"]

    E --> G
    F --> H
    G --> I["Fusion et reranking"]
    H --> I
    I --> J["LLM"]
    J --> K["Recommandations personnalisees"]
    K --> L["Skill Gap - prevu"]
    K --> M["Learning Roadmap - prevu"]
    K --> API
    API <--> P["PostgreSQL"]

    classDef done fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef future fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef deployed fill:#dbeafe,stroke:#2563eb,color:#172554

    class A,E,G,J,API,P done
    class B,C,D,H,I,R,K,L,M future
    class F deployed
```

- Vert : briques techniques deja implementees.
- Orange : fonctionnalites ou integrations futures.
- Bleu : services deployes, integration a poursuivre.

Cette architecture represente la vision finale du projet.
FastAPI et PostgreSQL sont operationnels depuis la seance 4.
Le GraphRAG et React restent a integrer.

## 4. Technologies principales

| Domaine | Technologie | Etat |
|---|---|---|
| Langage | Python | Utilise |
| Conteneurisation | Docker Compose | Fonctionnelle |
| Base vectorielle | Qdrant 1.9.0 | Operationnelle |
| Embeddings | BAAI/bge-m3 | Operationnels |
| Deep Learning | PyTorch / Sentence Transformers | Utilises |
| Dense Search | Qdrant / Cosine | Validee |
| Sparse Search | BM25 | Validee |
| Fusion hybride | RRF, k = 60 | Validee |
| Reranking | CrossEncoder MiniLM | Valide |
| Generation | Ollama / gemma2:2b | Testee |
| Evaluation RAG | Ragas 0.2.15 | Realisee |
| Base relationnelle | PostgreSQL 16 / asyncpg | Operationnelle |
| Base graphe | Neo4j | Deployee, graphe a construire |
| GraphRAG | Neo4j Graph Retrieval | Prevu |
| Backend | FastAPI / Pydantic v2 | Operationnel |
| Streaming | SSE / EventSourceResponse | Operationnel |
| ORM asynchrone | SQLAlchemy | Operationnel |
| Tests | Pytest / pytest-asyncio | 282 tests reussis |
| Frontend | React | Prevu |
| Suivi des experimentations | MLflow | Prevu |
| Versionnement | Git / GitHub | Fonctionnel |

## 5. Sources de données

### 5.1 ESCO — Référentiel européen métiers-compétences

Nous utilisons le référentiel officiel **ESCO v1.2.1**, contenant :

| Données | Volume |
|---|---:|
| Lignes de métiers dans le fichier source | 3 043 |
| Compétences | 13 960 |
| Relations métiers-compétences | 126 051 |
| Métiers uniques après nettoyage | **3 039** |

Les identifiants officiels ESCO sont conservés pour assurer la traçabilité et la cohérence des relations.

Les descriptions des métiers sont enrichies avec leurs compétences essentielles et optionnelles afin de constituer le corpus documentaire utilisé pour la recherche vectorielle.

### 5.2 Offres d'emploi

Un corpus d'offres d'emploi historiques sera exploité pour identifier les compétences, qualifications et expériences demandées par les employeurs.

Il permettra de compléter le référentiel ESCO par des exigences issues du marché de l'emploi.

**État : intégration prévue.**

### 5.3 Profils étudiants

Des CV et profils fictifs, anonymisés ou utilisés avec autorisation serviront à expérimenter :

- Le CV Parsing.
- L'extraction des compétences et expériences.
- Le rapprochement profil–métier.
- L'analyse des compétences manquantes.
- Les recommandations personnalisées.

**État : intégration prévue.**

## 6. Travaux réalisés — Séance 1 : Idéation et cadrage

Nous avons réalisé :

- La définition de la problématique et de la vision produit.
- L'identification des utilisateurs et des cas d'usage.
- La rédaction de la fiche de cadrage.
- La définition du périmètre et des livrables.
- La priorisation des fonctionnalités selon la méthode **MoSCoW**.
- La conception de l'architecture technique initiale.
- La comparaison des solutions vectorielles et le choix de Qdrant.
- La sélection d'ESCO comme référentiel principal.
- La structuration et la publication du dépôt GitHub.

**Mots-clés :** idéation, cadrage, MVP, backlog, MoSCoW, architecture, choix technologiques.

## 7. Travaux réalisés — Séance 2 : Ingestion et Vector Database

### 7.1 Exploration et préparation du corpus

Nous avons exploré les données ESCO, identifié les champs nécessaires et préparé les documents métiers pour l'indexation.

Les traitements comprennent :

- Data Exploration.
- Data Preprocessing.
- Nettoyage des documents.
- Suppression des doublons.
- Conservation des identifiants ESCO.
- Enrichissement des descriptions avec les compétences associées.

**Résultat : 3 039 documents métiers uniques.**

### 7.2 Chunking

Nous avons implémenté un découpage fondé sur les tokens du tokenizer BGE-M3.

Configuration principale :

| Paramètre | Valeur |
|---|---|
| Chunk size | 512 tokens |
| Chunk overlap | 64 tokens |
| Stratégie | Token-based chunking |
| Nombre de chunks | **3 314** |

L'overlap permet de préserver une partie du contexte entre les chunks successifs.

Cette stratégie n'est pas encore un *Semantic Chunking* fondé sur la détection des changements de sens.

### 7.3 Génération des embeddings

Nous utilisons le modèle préentraîné **BAAI/bge-m3**.

- Type : Dense Embeddings.
- Dimension : **1 024**.
- Normalisation des vecteurs.
- Exécution locale.
- Encodage des chunks par lots.

Chaque chunk est transformé en un vecteur numérique exploitable par Qdrant.

### 7.4 Indexation vectorielle dans Qdrant

Nous avons créé la collection principale :

`pathforge_esco`

Configuration :

- Distance : **Cosine**.
- Dimension vectorielle : **1 024**.
- Nombre de points validés : **3 314**.
- Recherche des voisins proches avec l'indexation vectorielle Qdrant.
- Stockage persistant via Docker Volume.

Chaque point contient également un payload avec des informations telles que :

- `title`
- `text`
- `source`
- `type`
- `occupation_uri`
- `chunk_index`

Ces métadonnées permettent d'identifier les sources et d'appliquer des filtres lors de la recherche.

### 7.5 Ingestion asynchrone

Le script `scripts/ingest.py` utilise **AsyncQdrantClient**.

Il prend en charge :

- La préparation des chunks.
- La vérification des points existants.
- La génération des embeddings manquants.
- L'indexation par lots.
- La reprise d'une ingestion interrompue.
- La vérification finale du nombre de points.
- Le mode simulation `--dry-run`.

Le script a été validé sur un corpus déjà entièrement indexé : **3 314 points attendus et 3 314 points présents**.

La reprise sans réindexation inutile a été vérifiée. Une nouvelle insertion asynchrone complète reste à valider séparément.

### 7.6 Recherche sémantique Top-K

Nous avons développé `scripts/search_test.py` pour interroger la collection Qdrant.

Fonctionnalités :

- Transformation de la question en embedding BGE-M3.
- Recherche vectorielle par similarité Cosine.
- Retour des meilleurs résultats Top-K.
- Affichage des scores de similarité.
- Affichage des titres, sources et identifiants ESCO.
- Filtrage par métadonnées.

Exemple de requête :

`Which occupations require Python, SQL and data analysis skills?`

Lors de notre test, **Data Analyst** a été retourné en première position avec un score de similarité de **0,6368**.

Ce score mesure une proximité vectorielle, et non une probabilité de compatibilité professionnelle.

### 7.7 Benchmark des stratégies de chunking

Nous avons préparé un benchmark comparant deux configurations :

| Configuration | Chunk size | Overlap | Collection |
|---|---:|---:|---|
| A | 512 | 64 | `pathforge_esco` |
| B | 256 | 32 | `pathforge_esco_256` |

Un jeu de **10 questions de test**, associé à des métiers ESCO attendus, a été préparé dans :

`data/benchmark/questions.json`

Les métriques prévues sont :

- **Hit@5** : présence du métier attendu parmi les cinq premiers métiers distincts.
- **MRR@5** : qualité du rang du premier métier attendu.
- Latence de recherche, si mesurée dans des conditions comparables.

**Etat actuel :** la collection pathforge_esco_256
est operationnelle avec 5182 chunks, des vecteurs de
1024 dimensions et une distance Cosine.

La collection initiale pathforge_esco correspond a
la configuration historique 512/64.

La collection 256/32 est utilisee par les moteurs RAG
de la seance 3. Cela ne constitue pas a lui seul une
preuve de superiorite de cette strategie de chunking.

## 8. Travaux realises - Seance 3 : Hybrid RAG et MLOps

### 8.1 Recherche hybride

Deux moteurs complementaires ont ete implementes :

- app/services/rag_engine.py : moteur metier.
- app/services/rag_chunk_engine.py : moteur chunk.

Le moteur metier recherche 300 chunks dans Qdrant,
puis conserve jusqu'a 20 metiers distincts.
Le moteur chunk recherche directement 20 extraits.

La recherche Dense et BM25 est executee en parallele.

La fusion Reciprocal Rank Fusion utilise k = 60.
Les 20 meilleurs candidats sont transmis au CrossEncoder,
qui conserve les cinq meilleurs resultats.

Modele de reranking :
cross-encoder/ms-marco-MiniLM-L-6-v2.

Ce modele plus leger a ete choisi pour une execution CPU.
Son acceptation comme alternative au modele BGE propose
dans le cours reste a confirmer avec le professeur.

### 8.2 Generation augmentee

La generation utilise Ollama et le modele gemma2:2b.

Configuration :

| Parametre | Valeur |
|---|---|
| Documents transmis | 5 |
| Taille maximale par document | 1200 caracteres |
| Fenetre de contexte | 4096 tokens |
| Generation maximale | 180 tokens |
| Temperature | 0 |

Le prompt impose de s'appuyer sur les documents ESCO,
de ne pas inventer de competences et de justifier
les recommandations.

En seance 3, la generation etait associee au moteur metier.
Depuis la seance 4, le backend utilise le moteur chunk asynchrone.

### 8.3 Golden Dataset

Le fichier data/benchmark_golden.json contient
15 profils de reference valides humainement.

Chaque profil associe une question, un metier attendu,
une reference et des sources ESCO identifiables.

### 8.4 Evaluation du retrieval

Benchmark sur 15 profils, au niveau metier :

| Metrique | Avant reranking | Apres reranking |
|---|---:|---:|
| Hit@5 | 86.67 % | 100 % |
| MRR@5 | 0.6411 | 0.6389 |

Le reranking ameliore la couverture des metiers attendus,
mais ne garantit pas une amelioration de chaque classement.

### 8.5 Cas de demonstration Flash-Audit

Profil P02 : Machine Learning, Python, PyTorch et TensorFlow.

| Critere | Dense Search | Hybrid RAG + Reranking |
|---|---|---|
| Premier resultat | Electromechanical Engineer | Artificial Intelligence Engineer |
| Rang du metier attendu | 12 | 1 |

Gain observe : 11 positions.

Ce cas a ete selectionne retrospectivement dans le
benchmark du moteur chunk. Il illustre un succes du
pipeline sans demontrer une amelioration systematique.

### 8.6 Evaluation Ragas

Evaluation sur trois reponses generees par le moteur metier.

| Metrique | Score moyen | Objectif | Etat |
|---|---:|---:|---|
| Faithfulness | 1.0000 | 0.85 | Atteint |
| Answer Relevancy | 0.6147 | 0.80 | Non atteint |
| Context Recall | 1.0000 | 0.80 | Atteint |

Les evaluations utilisent un juge LLM local.
Ces scores portent sur trois profils et ne constituent
pas une garantie generale d'absence d'hallucinations.

### 8.7 Benchmark de latence

| Composant | Latence moyenne |
|---|---:|
| Embedding | 782.22 ms |
| Qdrant | 2103.34 ms |
| BM25 | 69.30 ms |
| Retrieval parallele | 2887.22 ms |
| RRF | 0.07 ms |
| Reranking | 1854.70 ms |
| Retrieval total | 4742.00 ms |

Les mesures concernent 15 profils du moteur metier.
Les operations paralleles ne doivent pas etre additionnees.

| Pipeline complet - 3 profils | Temps moyen |
|---|---:|
| Retrieval | 7.96 s |
| Generation | 59.58 s |
| Total | 67.54 s |
| TTFT mesure separement | 27.64 s |

La generation represente environ 88 % du temps total.
Les objectifs de latence ne sont pas encore atteints.

Le gain observe entre les benchmarks sequentiel et
parallele est de 19.03 %. Les mesures proviennent de
runs distincts et non d'un benchmark A/B controle.

### 8.8 Livrables et resultats

- [PoC Hybrid RAG](rag_hybrid_poc.py)
- [Moteur RAG](app/services/rag_engine.py)
- [Moteur chunk](app/services/rag_chunk_engine.py)
- [Golden Dataset](data/benchmark_golden.json)
- [Fiche evaluation MLOps](fiche_evaluation_ia.md)
- [Resultats retrieval](data/benchmark/results_golden_retrieval_15.json)
- [Resultats Ragas](data/benchmark/ragas_summary_3_profiles.json)
- [Benchmark latence](data/benchmark/latency_detailed_parallel.json)
- [Benchmark TTFT](data/benchmark/ttft_benchmark.json)
- [Cas Flash-Audit P02](data/benchmark/flash_audit_case_p02.json)
- [Cas de reranking chunk](data/benchmark/chunk_reranking_trap_cases.json)


## 9. Travaux realises - Seance 4 : Backend API asynchrone

### 9.1 Objectif

Transformer le prototype Hybrid RAG de la seance 3
en un service REST asynchrone, capable de transmettre
progressivement les reponses du LLM et de conserver
les conversations et leurs sources.

### 9.2 Architecture operationnelle

```mermaid
flowchart TD
    U["Client HTTP / futur frontend"] --> API["FastAPI"]
    API --> DTO["Validation Pydantic v2"]
    DTO --> RAG["Async RAG Service"]
    RAG --> D["AsyncQdrantClient - Dense Search"]
    RAG --> B["BM25 - Sparse Search"]
    D --> F["Fusion RRF"]
    B --> F
    F --> CE["CrossEncoder"]
    CE --> CT["Context Manager"]
    CT --> L["Ollama - gemma2:2b"]
    L --> SSE["Streaming SSE"]
    SSE --> U
    CT --> PG["SQLAlchemy async / PostgreSQL"]
    L --> PG
```

Les operations reseau utilisent des clients asynchrones.
Les calculs CPU sont executes hors de la boucle AsyncIO.
Les modeles sont initialises au demarrage du backend.

### 9.3 Organisation du backend

| Dossier | Responsabilite |
|---|---|
| app/api/ | Routes REST et streaming SSE |
| app/core/ | Base de donnees, dependances, exceptions |
| app/schemas/ | DTOs et validation Pydantic |
| app/models/ | Modeles relationnels SQLAlchemy |
| app/services/ | Retrieval, generation, citations et persistance |
| tests/ | Tests automatises |

### 9.4 Endpoints disponibles

| Methode | Endpoint | Fonction |
|---|---|---|
| GET | / | Informations API |
| GET | /health | Etat des services |
| POST | /api/v1/chat/sync | Reponse complete |
| POST | /api/v1/chat/stream | Reponse progressive SSE |
| GET | /api/v1/history | Historique pagine |
| GET | /docs | Documentation Swagger |
| GET | /openapi.json | Specification OpenAPI |

### 9.5 Streaming SSE

Le flux contient les evenements suivants :

| Evenement | Role |
|---|---|
| status | Progression du traitement |
| sources | Chunks ESCO retenus |
| token | Fragment de reponse genere |
| done | Fin, sources et metriques |
| error | Erreur pendant le streaming |

Le backend utilise EventSourceResponse et un client
HTTP asynchrone pour interroger Ollama.

### 9.6 Gestion du contexte et citations

- top_k accepte entre 1 et 20.
- Maximum de 5 chunks transmis au LLM.
- Maximum de 1200 caracteres par extrait.
- Budget approximatif du prompt : 9000 octets UTF-8.
- Fenetre Ollama : 4096 tokens.
- Score principal des citations : RRF.
- Scores Cosine et CrossEncoder conserves en metadata.

Le budget en octets ne constitue pas une garantie
exacte du nombre de tokens.

Les sources retenues sont transmises au client et
enregistrees dans PostgreSQL.

### 9.7 Persistance PostgreSQL

```mermaid
erDiagram
    CHAT_MESSAGES ||--o{ CITED_CHUNKS : contains
    CHAT_MESSAGES ||--|| AUDIT_LOGS : records
```

| Table | Contenu |
|---|---|
| chat_messages | Session, prompt, reponse, sources, latences |
| cited_chunks | Extraits ESCO, rang et scores |
| audit_logs | Modele, tokens et metriques de generation |

La persistance utilise SQLAlchemy asynchrone et asyncpg.

Les tests fonctionnels ont confirme la sauvegarde de
3 conversations, 10 chunks sources et 3 audits.

### 9.8 Validation et tests

| Indicateur | Resultat |
|---|---|
| Tests automatises | 282/282 |
| Taux de reussite | 100 % |
| Duree de la suite | 31.03 secondes |
| Erreur HTTP 422 | Validee |
| Erreur HTTP 500 | Validee |
| Streaming SSE reel | Valide |
| Endpoint synchrone | Valide |
| Historique PostgreSQL | Valide |

Commande :

```powershell
python -m pytest -q --tb=short --disable-warnings
```

Les tests unitaires utilisent des services simules
pour isoler les dependances externes.

### 9.9 Mesures de performance preliminaires

Dernier appel SSE reel, profil cybersecurity :

| Metrique | Valeur |
|---|---:|
| Retrieval | 5061.55 ms |
| TTFT global | 24869.48 ms |
| Generation LLM | 55609.95 ms |
| Persistance PostgreSQL | 26.43 ms |
| Latence totale | 60701.75 ms |

Ces mesures concernent un appel individuel et ne
constituent pas un benchmark statistique.

L'objectif TTFT inferieur a 500 ms n'est pas atteint.
La generation locale reste le principal facteur de latence.

### 9.10 Demarrage du backend


Sur une nouvelle machine, copier .env.example vers .env.
Remplacer le mot de passe exemple par un mot de passe local
avant la premiere initialisation de PostgreSQL.

Ne jamais publier le fichier .env.
Sur une installation existante, conserver la configuration actuelle.


Prerequis : corpus ESCO prepare, collection Qdrant
pathforge_esco_256 disponible, modele gemma2:2b installe
et configuration PostgreSQL dans le fichier .env local.

```powershell
docker compose up -d
docker compose ps
ollama list
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Documentation interactive :

http://127.0.0.1:8000/docs

Verification des services :

```powershell
curl.exe -s http://127.0.0.1:8000/health
```

Test du streaming depuis PowerShell :

```powershell
$body = @{
    session_id = [guid]::NewGuid().ToString()
    prompt = "Which career suits my Python and SQL skills?"
    top_k = 3
} | ConvertTo-Json -Compress

$body | curl.exe -N -X POST "http://127.0.0.1:8000/api/v1/chat/stream" -H "Content-Type: application/json" --data-binary "@-"
```

Les requetes de demonstration sont disponibles dans
[requests.http](requests.http).

### 9.11 Limites et perspectives

- Objectif de latence TTFT non atteint.
- Citations textuelles du LLM a ameliorer.
- Backpressure et deconnexion client a verifier en conditions reelles.
- Evaluation qualitative du nouveau pipeline chunk a approfondir.
- Authentification et isolation des utilisateurs non implementees.
- Backend destine actuellement a une demonstration locale.
- Integration future du frontend React et du GraphRAG.

---

## 10. Démarrage local

### Installation des dependances

```powershell
python -m pip install -r requirements.txt
python -m pip check
```

Le fichier requirements.txt contient un instantane
des dependances de notre environnement de developpement.

Une installation sur une nouvelle machine reste a valider.
Les donnees ESCO, les modeles et les services externes
doivent etre prepares separement.

### Demonstration du RAG hybride

Demarrer Docker Desktop et les services :

```powershell
docker compose up -d
docker compose ps
```

Verifier la collection active :

```powershell
$q = Invoke-RestMethod http://localhost:6333/collections/pathforge_esco_256
$q.result.points_count
$q.result.status
```

Verifier Ollama et le modele local :

```powershell
ollama list
```

Le modele gemma2:2b doit etre disponible.

Executer le PoC :

```powershell
python rag_hybrid_poc.py
```

Consulter la fiche fiche_evaluation_ia.md pour les
resultats experimentaux et leurs limites.

### Prérequis

- Git
- Docker Desktop
- Docker Compose
- Python
- Environnement virtuel Python et dépendances du projet

### Démarrer les services

Depuis la racine du projet :

```powershell
docker compose up -d
```

Vérifier les conteneurs :

```powershell
docker compose ps
```

### Accéder à Qdrant

Tableau de bord :

http://localhost:6333/dashboard

### Vérifier l'ingestion

```powershell
python scripts/ingest.py --dry-run
```

### Exécuter une recherche vectorielle

```powershell
python scripts/search_test.py --query "Which occupations require Python, SQL and data analysis skills?"
```

### Arrêter les services

```powershell
docker compose down
```

Les données Qdrant sont conservées dans un volume Docker, sauf suppression explicite de ce volume.

**Remarque :** le corpus préparé `data/processed/esco_documents_clean.json` doit être disponible pour l'ingestion. Il est exclu du dépôt Git actuel ; sa préparation nécessite les données ESCO et les scripts correspondants.

## 11. Répartition des responsabilités — Équipe de trois personnes

| Module | Responsabilités | Livrable attendu |
|---|---|---|
| **Personne 1 — Profile Intelligence AI / RAG** | CV Parsing, extraction LLM des compétences et expériences, Document RAG, recherche hybride Qdrant + BM25, API d'analyse de profil | Profil étudiant structuré avec compétences extraites |
| **Personne 2 — Job & Career Intelligence AI / GraphRAG** | Analyse des offres d'emploi, extraction des compétences, graphe Neo4j, Graph Retrieval, recherche de métiers, matching | Métiers adaptés et compétences exigées |
| **Personne 3 — Career Copilot & Recommendation AI / LLM** | Orchestration RAG/GraphRAG, Skill Gap Analysis, Learning Roadmap, Cross-Encoder, évaluation Ragas | Recommandations personnalisées et plan d'apprentissage |

L'ingestion ESCO et la recherche vectorielle déjà réalisées constituent une base technique commune, principalement utile au module Job & Career Intelligence.

Les tests d'intégration et la validation finale seront effectués collectivement.

## 12. Documentation

Le projet comprend notamment :

- `fiche_cadrage_projet.md` — Problématique, objectifs et périmètre.
- `matrice_moscow_backlog.md` — Priorisation MoSCoW.
- `scripts/prepare_esco.py` — Préparation du corpus.
- `scripts/clean_esco.py` — Nettoyage et déduplication.
- `scripts/ingest.py` — Ingestion asynchrone.
- `scripts/ingest_full.py` — Script d'indexation complète.
- `scripts/search_test.py` — Recherche sémantique.
- `scripts/ingest_benchmark_256.py` — Deuxième stratégie de chunking.
- `scripts/check_benchmark.py` — Validation des questions de benchmark.
- `data/benchmark/questions.json` — Jeu de questions d'évaluation.

## 13. Etat d'avancement

### Realise

- [x] Seance 1 : ideation, cadrage et MoSCoW.
- [x] Architecture cible et choix technologiques.
- [x] Seance 2 : preparation du corpus ESCO.
- [x] Nettoyage de 3039 metiers uniques.
- [x] Chunking et embeddings BGE-M3.
- [x] Collection active de 5182 chunks dans Qdrant.
- [x] Recherche vectorielle et filtrage.
- [x] Seance 3 : Dense Search + BM25.
- [x] Recherche parallele et fusion RRF.
- [x] Reranking CrossEncoder.
- [x] PoC au niveau chunk.
- [x] Moteur RAG au niveau metier.
- [x] Generation locale avec Ollama.
- [x] Golden Dataset de 15 profils.
- [x] Evaluation Ragas sur 3 profils.
- [x] Benchmarks retrieval, latence et TTFT.
- [x] Cas de demonstration Flash-Audit.
- [x] Documentation des architectures.
- [x] Seance 4 : backend FastAPI asynchrone.
- [x] Streaming SSE et generation progressive.
- [x] Persistance PostgreSQL asynchrone.
- [x] Validation Pydantic v2 et documentation OpenAPI.
- [x] Gestion standardisee des exceptions HTTP.
- [x] Validation de 282 tests automatises.
- [x] Fichier requests.http.

### A ameliorer

- [ ] Answer Relevancy.
- [ ] Latence de generation et TTFT.
- [ ] Reproductibilite sur une nouvelle machine.
- [ ] Evaluation sur un corpus plus large.
- [ ] Validation du choix du CrossEncoder.
- [ ] Validation complete de l'ingestion asynchrone.

### Prochaines etapes

- [ ] Integration des profils et CV etudiants.
- [ ] Integration des offres d'emploi.
- [ ] Normalisation multi-source.
- [ ] Construction du Knowledge Graph Neo4j.
- [ ] Graph Retrieval et orchestration GraphRAG.
- [ ] Skill Gap Analysis.
- [ ] Learning Roadmap.
- [ ] Suivi des experimentations avec MLflow.
- [ ] Interface React.
- [ ] Tests d'integration et validation finale.

## 14. Limites

PathForge AI est un outil d'aide a l'orientation
professionnelle, et non un outil de certification
des competences ou de garantie de recrutement.

Le corpus actuel repose sur ESCO. Les offres d'emploi
et les CV reels ne sont pas encore integres.

Le backend est operationnel. Le GraphRAG et le frontend
restent a developper.

Les evaluations actuelles portent sur 15 profils pour
le retrieval et 3 profils pour Ragas.

La pertinence des reponses et la latence de generation
doivent encore etre ameliorees.

Les resultats actuels valident un prototype technique,
et non un systeme complet pret pour la production.

<!-- FINAL_POLISH_START -->

## Dernières corrections de la version finale

- Interface de discussion épurée.
- Sources documentaires repliées par défaut.
- Citations interactives conservées.
- Streaming SSE réel avec affichage progressif des mots complets.
- Arrêt de la génération disponible.
- Authentification et historique privé conservés.
- Mode invité sans persistance des conversations.
- Glossaire français partiel et correspondance bilingue exacte.
- Aucun changement du corpus ou de son indexation.

### Dernière mesure réelle de latence

| Indicateur | Valeur |
|---|---:|
| Premier jeton côté client | 142.95 s |
| Durée totale | 159.28 s |
| Traduction | 43.99 s |
| Recherche documentaire | 3.49 s |
| Évaluation du prompt LLM | 90.98 s |

Le scénario P06 a retrouvé et cité le métier attendu.
Aucune citation invalide n'a été détectée.

La pause temporaire du service de télémétrie SQL Server
n'a pas amélioré la latence observée. Le service Windows
a été restauré.

Le test comparant le réglage Ollama par défaut à quatre
threads n'a pas démontré de gain fiable. La configuration
par défaut est conservée.

La génération CPU reste une limite documentée.
Les résultats ne constituent pas une garantie générale
de latence ou de précision.

Preuves :
- `data/benchmark/session7_final_latency.json`
- `data/benchmark/session7_cpu_threads.json`

<!-- FINAL_POLISH_END -->
