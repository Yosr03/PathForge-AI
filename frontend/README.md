# PathForge AI — Frontend

PathForge AI aide les étudiants à explorer les métiers du référentiel ESCO, à comparer les compétences qu’ils déclarent avec celles d’un métier et à construire un parcours d’apprentissage. L’interface Next.js communique avec FastAPI pour l’authentification, l’analyse des compétences et l’assistant conversationnel.

**Session 5 · Frontend et intégration API · Nour Essaied**

| Contribution | Branche | Cible |
| --- | --- | --- |
| [PR #7 — Interface et intégration initiales](https://github.com/Yosr03/PathForge-AI/pull/7) | `feature/s5-frontend` | `develop` |
| [PR #8 — Améliorations de l’interface étudiante](https://github.com/Yosr03/PathForge-AI/pull/8) | `fix/s5-student-ui` | `develop` |

## Démarrage local

Prévoir Node.js 22, npm et le backend PathForge AI configuré avec PostgreSQL, Qdrant et Ollama. Les commandes PowerShell ci-dessous se lancent depuis le dossier `frontend`.

```powershell
npm ci
if (-not (Test-Path .env.local)) {
    Copy-Item .env.local.example .env.local
}
npm run dev
```

Ouvrir [l’interface locale](http://localhost:3000). Vérifier que la valeur de `NEXT_PUBLIC_API_URL` dans `.env.local` correspond à l’adresse du backend accessible depuis le navigateur. Pour la configuration locale utilisée en recette, la valeur est `http://localhost:8000`.

Le backend doit autoriser l’origine exacte de l’interface dans sa configuration CORS. En cas de changement de port, vérifier également les origines autorisées. Le point d’accès [OpenAPI](http://localhost:8000/openapi.json) permet de vérifier que l’API répond.

## Parcours utilisateur

| Page | Fonctionnalités |
| --- | --- |
| Découvrir · `/` | Accueil personnalisé et accès aux étapes d’orientation. |
| Profil · `/profile` | Nom et prénom séparés, formation, compétences, projets, stages et ambitions. |
| Métiers · `/careers` | Quatre métiers prédéfinis à découvrir, recherche dans le catalogue ESCO local et indication du métier ciblé. |
| Compétences · `/skills` | Compétences déclarées, correspondances essentielles, intitulés à vérifier et carte synthétique avec libellés adaptatifs. |
| Parcours · `/roadmap` | Compétences essentielles et complémentaires en listes dépliables, projet pratique et préparation du portfolio. Le bouton « Affiner avec l’assistant » ouvre la conversation sans envoyer de question. |
| Assistant IA · `/assistant` | Réponses progressives, citations, fiches métiers et historique. |

### Interpréter l’analyse des compétences

Le frontend transmet au backend l’identifiant du métier et les compétences déclarées. Le backend renvoie les correspondances et les pourcentages de couverture. La méthode déclarée, `normalized_exact_v1`, compare les libellés après normalisation. Les synonymes et variantes peuvent donc rester sans correspondance.

Par exemple, 6 compétences essentielles reconnues sur 31 donnent une couverture de 19,4 %. Ce chiffre décrit la correspondance entre les intitulés. Il ne mesure ni le niveau de maîtrise ni les chances de réussite professionnelle. La carte affiche un aperçu de deux compétences déclarées et deux compétences à vérifier au maximum.

Le parcours est indicatif. Après une modification du profil ou un changement de métier, relancer l’analyse pour l’actualiser.

### Assistant et sources

- Le streaming SSE affiche les étapes de recherche et de génération. Le bouton Stop interrompt le flux avec `AbortController`.
- Chaque nouvelle conversation reçoit un UUID. Les réponses sont rendues en Markdown et peuvent être copiées.
- Les citations ouvrent une fiche ESCO avec la description et, lorsque le contenu le permet, les compétences essentielles et complémentaires. Les citations historiques chargent le titre de la fiche lorsqu’il est disponible.
- L’interface étudiante masque les identifiants de fragments, les URI brutes et les scores de recherche. Depuis la PR #8, elle n’affiche plus de tableau de performances. Le backend conserve ses métriques de recherche et de génération.

## Authentification et stockage

L’inscription demande le nom, le prénom, l’adresse électronique et le mot de passe. FastAPI utilise Argon2 pour le hachage des mots de passe et un cookie de session HttpOnly. Le serveur vérifie la session et filtre les messages ainsi que leur décompte par utilisateur. La migration PostgreSQL associée à l’authentification est additive.

| Données | Comportement |
| --- | --- |
| Conversations authentifiées | Enregistrement dans PostgreSQL avec l’identifiant du propriétaire. La déconnexion révoque la session. |
| Mode invité | Stockage temporaire en mémoire côté interface. Les routes de chat synchrone et SSE ignorent l’enregistrement des conversations invitées en base. |
| Profil étudiant et index de l’historique | Stockage local au navigateur, avec des clés distinctes par compte. Les corrections du nom et du prénom dans le profil restent locales. |
| Recherche, renommage et retrait d’une conversation | Gestion locale de l’index. Le retrait ne supprime pas définitivement les messages en base. |

La synchronisation complète entre appareils et la suppression définitive en base restent à implémenter. Avant toute exposition publique, prévoir HTTPS, vérifier la configuration des cookies et des origines autorisées, puis effectuer une revue de sécurité.

## Architecture et code

Next.js, React et TypeScript composent l’interface. Le projet utilise Tailwind CSS, Lucide React, React Markdown et Fetch Event Source. FastAPI expose les routes REST et SSE. PostgreSQL conserve les comptes, sessions et conversations. Le moteur RAG hybride utilise Qdrant pour la recherche et Ollama pour la génération locale.

| Dossier | Rôle |
| --- | --- |
| `src/app/` | Pages, routes et styles globaux |
| `src/components/` | Authentification, navigation, chat et fiches ESCO |
| `src/hooks/` | Profil, streaming et préférences d’affichage |
| `src/services/` | Client API |
| `src/lib/` | Historique et stockage par compte |
| `src/types/` | Contrats TypeScript |
| `src/data/` | Catalogue local des métiers |

## Docker

Le fichier `Dockerfile.frontend` produit une image multi-stage avec Next.js standalone, un utilisateur non-root et un contrôle de santé HTTP. Définir `NEXT_PUBLIC_API_URL` lors de la construction de l’image.

Pour un premier lancement local, libérer le port 3000 et vérifier que le nom du conteneur est disponible. Depuis `frontend`, exécuter les commandes suivantes.

```powershell
docker build -f Dockerfile.frontend --build-arg NEXT_PUBLIC_API_URL=http://localhost:8000 -t pathforge-frontend:s5-final .
if ($LASTEXITCODE -ne 0) { throw "Échec du build Docker" }
docker run -d --name pathforge-frontend-s5-final -p 127.0.0.1:3000:3000 pathforge-frontend:s5-final
```

Si le conteneur existe déjà et qu’il est arrêté, utiliser `docker start pathforge-frontend-s5-final` pour relancer sa version existante. Après le démarrage, attendre la fin du contrôle de santé.

```powershell
docker ps --filter "name=pathforge-frontend-s5-final"
docker inspect --format '{{.State.Health.Status}}' pathforge-frontend-s5-final
docker exec pathforge-frontend-s5-final id
(Invoke-WebRequest "http://localhost:3000" -UseBasicParsing).StatusCode
(Invoke-WebRequest "http://localhost:8000/openapi.json" -UseBasicParsing).StatusCode
```

L’intégration dans `docker-compose.prod.yml` relève du déploiement du projet. La PR #8 porte uniquement sur le frontend.

## Validation

Pour reproduire les contrôles frontend depuis `frontend` avec les dépendances installées, exécuter les trois commandes suivantes.

```powershell
npx tsc --noEmit
npx eslint src --max-warnings 0
npm run build
```

### Résultats locaux de la session 5

| Périmètre | Contrôle | Résultat consigné |
| --- | --- | --- |
| Livraison initiale · PR #7 | Dépendances et compilation Python | Réussies |
| Livraison initiale · PR #7 | Pytest et Ruff | 294 tests réussis, lint et format conformes |
| Livraison initiale · PR #7 | Authentification et isolation | 6 scénarios sur 6 validés |
| Livraison initiale · PR #7 | Assistant IA | 8 scénarios sur 8 validés |
| Interface révisée · PR #8 · `aa0bf95` | TypeScript, ESLint et build Next.js | Codes de sortie 0 |
| Interface révisée · PR #8 · `aa0bf95` | Construction de l’image Docker | Réussie |
| Interface révisée · PR #8 · `aa0bf95` | Conteneur frontend | `healthy`, UID 1001, HTTP 200 |
| Interface révisée · PR #8 · `aa0bf95` | Disponibilité de l’API | HTTP 200 sur `/openapi.json` |
| Interface révisée · PR #8 · `aa0bf95` | Orientation professionnelle | Recette manuelle validée sur le frontend conteneurisé |

Les résultats ci-dessus proviennent des essais locaux. Les contrôles GitHub Actions sont consultables sur chaque Pull Request.

### Scénario de recette manuelle

1. Enregistrer un profil étudiant et vérifier le prénom à l’accueil.
2. Rechercher « Artificial Intelligence Engineer » et vérifier le métier ciblé dans la page Compétences.
3. Comparer les correspondances essentielles et les compétences à vérifier, puis ouvrir le parcours.
4. Accéder à l’assistant, envoyer une question et ouvrir une citation ESCO. Vérifier aussi une réponse restaurée depuis l’historique.
5. Dans le même navigateur, changer de compte et vérifier que les conversations du premier compte sont absentes. Tester ensuite le mode invité.

La génération locale peut être lente ou atteindre la limite de sortie du modèle. Lors des essais, certaines réponses ont été produites en anglais malgré une question en français. Vérifier la langue, la complétude et la pertinence des recommandations avant une démonstration.
