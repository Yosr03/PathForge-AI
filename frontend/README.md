# PathForge AI - Frontend

Interface intelligente d'orientation universitaire et professionnelle,
connectee au backend FastAPI et au moteur Hybrid RAG sur le corpus ESCO.

## Contribution

- Responsable : Nour Essaied
- Session 5 : Frontend et integration API
- Branche : feature/s5-frontend

## Technologies

- Next.js et React
- TypeScript
- Tailwind CSS
- Lucide React
- React Markdown
- Fetch Event Source
- Docker

## Fonctionnalites

### Authentification

- Inscription avec nom, prenom, email et mot de passe.
- Connexion et deconnexion.
- Mode invite.
- Hachage des mots de passe avec Argon2id.
- Sessions serveur avec cookies HttpOnly.
- Isolation des conversations par utilisateur.
- Migration additive du schema PostgreSQL.

### Assistant IA

- Streaming SSE avec affichage progressif des reponses.
- Affichage des etats de recherche et de generation.
- Interruption du streaming avec AbortController.
- Nouvelle conversation avec identifiant UUID.
- Rendu Markdown des reponses.
- Citations ESCO et consultation du contenu des sources.
- Historique des conversations authentifiees.
- Recherche, renommage et retrait local des conversations.

### Analytics

- Time To First Token (TTFT).
- Temps de retrieval.
- Temps de generation.
- Latence totale.
- Nombre de tokens et debit lorsque disponibles.
- Indicateurs issus des mesures reelles du backend.

### Orientation professionnelle

- Consultation du catalogue ESCO.
- Recherche et selection des metiers.
- Profil etudiant personnalisable.
- Calcul du Skill Gap via le backend.
- Parcours indicatif base sur les competences manquantes.

## Architecture

    Navigateur
        |
        v
    Next.js / React
        |
        | REST + SSE
        v
    FastAPI
        |
        +-- PostgreSQL : comptes, sessions et conversations
        +-- Qdrant : recherche vectorielle
        +-- Hybrid RAG : retrieval et reranking
        +-- Ollama : generation locale

## Organisation du frontend

    frontend/
    |-- src/
    |   |-- app/          Routes et pages
    |   |-- components/   Interface et authentification
    |   |-- hooks/        Streaming et gestion du profil
    |   |-- services/     Client API
    |   |-- lib/          Historique et stockage isole
    |   |-- types/        Contrats TypeScript
    |   |-- data/         Catalogue ESCO
    |-- Dockerfile.frontend
    |-- .dockerignore
    |-- .env.local.example
    |-- package.json
    |-- package-lock.json

## Prerequis

- Node.js 22
- npm
- Backend PathForge AI operationnel
- PostgreSQL, Qdrant et Ollama
- Docker pour le deploiement conteneurise

## Lancement en developpement

Depuis le dossier frontend :

```powershell
npm ci
Copy-Item .env.local.example .env.local
npm run dev

```

Interface : http://localhost:3000
Backend : http://localhost:8000

## Configuration

NEXT_PUBLIC_API_URL=http://localhost:8000

Cette variable doit etre configuree au moment du build Docker.
Le backend doit autoriser l'origine du frontend dans sa configuration CORS.

## Docker

Depuis le dossier frontend :

```powershell
docker build -f Dockerfile.frontend --build-arg NEXT_PUBLIC_API_URL=http://localhost:8000 -t pathforge-frontend:s5 .
docker run -d --name pathforge-frontend-s5 -p 3000:3000 pathforge-frontend:s5
```

Le port 3000 doit etre libre.

Le Dockerfile utilise un build multi-stage, Next.js standalone,
un utilisateur non-root et un healthcheck HTTP.

## Validation technique

| Controle | Resultat |
|---|---|
| Dependances Python | PASS |
| Compilation Python | PASS |
| Tests backend Pytest | 294/294 PASS |
| Authentification et isolation | 6/6 PASS |
| Assistant IA | 8/8 PASS |
| Orientation professionnelle finale | A confirmer |
| TypeScript et ESLint finaux | A confirmer |
| Build et Healthcheck Docker finaux | A confirmer |

## Limites connues

- Les conversations des invites ne sont pas conservees en base.
- Les conversations authentifiees sont isolees par utilisateur.
- Le profil et l'index des conversations restent locaux au navigateur.
- Le renommage et le retrait des conversations sont locaux.
- La synchronisation multi-appareils et la suppression definitive
  en base restent a implementer.
- Le Skill Gap mesure une correspondance textuelle avec ESCO.
- Le parcours propose est indicatif.
- La generation locale peut prendre plusieurs minutes.
- Une exposition publique necessite HTTPS et une revue de securite.

## Integration finale

Le frontend est prepare pour son integration dans docker-compose.prod.yml
par le responsable du deploiement.

Branche : feature/s5-frontend
Destination de la Pull Request : develop
