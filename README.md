# Template Digital.ai Release - ArgoCD GitOps Helm Deployer (Hybrid)

Template réutilisable pour Digital.ai Release (anciennement XebiaLabs XL Release) permettant de déployer des composants Kubernetes via ArgoCD en utilisant des charts Helm. Les composants et environnements sont lus depuis un **repo GitLab de configuration** ; l'utilisateur choisit les composants à déployer. Chaque composant peut pointer vers **son propre repository GitLab** contenant le chart Helm (mode *mixed*).

> **Approche hybride** : ce template utilise des **scripts Python** pour la lecture GitLab et la logique métier (planification, filtrage, validation, rapport), et les **task types natifs préconfigurés** du serveur Digital.ai Release pour les actions ArgoCD (création/sync/attente).

> **Important** : les configurations partagées suivantes sont DÉJÀ PRÉDÉFINIES sur le serveur Digital.ai Release. Ce template ne les crée pas :
> - `gitlab_server` = `devopstc-gitlab`
> - `argocdServer` = `devopstc-argocd-NPRD-INST`

## Architecture

```
Digital.ai Release
        │
        │ 1. Scripts Python : lire components.yaml & environments.yaml
        ▼
Repository GitLab de configuration
  ├── config/components.yaml      # liste des composants + repo du chart
  └── config/environments.yaml    # liste des environnements K8s
        │
        │ 2. Scripts Python : parser, filtrer, planifier
        ▼
Plan de déploiement (JSON)
        │
        │ 3. Tâches natives ArgoCD : créer/sync applications
        ▼
ArgoCD  ──►  Kubernetes
        │
        │ Chart Helm lu depuis le repo GitLab du composant
        ▼
Repo GitLab du composant (api-chart, web-chart, worker-chart, ...)
```

## Contenu du projet

```
digital-ai-release-template/
├── template/
│   ├── ai-release-argo-gitops-template.yaml    # Template hybride principal
│   └── MAPPING_TASK_TYPES.md                   # Guide de mapping des task types
├── scripts/
│   ├── config_resolver.py                      # Résolution variables globales
│   ├── gitlab_reader.py                        # Lecture API GitLab (fallback Python)
│   ├── deployment_planner.py                   # Matrice + filtres utilisateur
│   ├── argocd_client.py                        # Client ArgoCD (fallback Python)
│   ├── validator.py                            # Validation
│   └── reporter.py                             # Rapport
├── config/
│   └── global-variables.yaml                   # Référence des variables globales
└── examples/gitlab-repo/
    ├── config/components.yaml
    ├── config/environments.yaml
    └── README.md
```

## Prérequis

### Configurations partagées déjà présentes sur le serveur Digital.ai Release

Le template les consomme via `scripts/config_resolver.py`. Les noms attendus sont :

| Configuration partagée | Valeur sur le serveur | Usage |
|------------------------|----------------------|-------|
| `gitlab_server` | `devopstc-gitlab` | Connexion GitLab (URL + token) |
| `argocdServer` | `devopstc-argocd-NPRD-INST` | Connexion ArgoCD (URL + credentials) |

> Le module `config_resolver.py` tente d'abord de lire les propriétés des configurations partagées (objets Python), puis fallback sur les variables globales classiques (`gitlab.url`, `gitlab.token`, `argocd.url`, `argocd.username`, `argocd.password`). Si votre serveur n'expose pas les propriétés des objets de configuration partagée dans les scripts Python, le fallback utilisera ces variables globales.

### Task types natifs ArgoCD préconfigurés sur le serveur

La lecture GitLab est faite en **Python** (pas de task type natif requis). Pour les actions ArgoCD, le template utilise des noms génériques. Vous devez les remplacer par les noms exacts de votre serveur. Voir `template/MAPPING_TASK_TYPES.md` pour le guide complet.

Exemples de noms à adapter :
- `argocd.TestConnection` → votre task type de test de connexion ArgoCD
- `argocd.CreateApplication` → votre task type de création/mise à jour d'application
- `argocd.SyncApplication` → votre task type de synchronisation
- `argocd.WaitForHealthy` → votre task type d'attente de santé

### Repositories GitLab

- **Repo de configuration** : contient `config/components.yaml` et `config/environments.yaml`.
- **Repo par composant** (optionnel) : chaque composant peut définir `chart_repo_url` dans `components.yaml`. Si absent, le composant utilise le repo par défaut enregistré dans ArgoCD.

> Les repos GitLab utilisés comme source Helm doivent être préalablement enregistrés dans ArgoCD (`Settings > Repositories`).

## Installation

1. **Identifier** les noms exacts des task types natifs GitLab et ArgoCD sur votre serveur Digital.ai Release.
2. **Adapter** le mapping dans `template/MAPPING_TASK_TYPES.md` et dans le fichier `template/ai-release-argo-gitops-template.yaml`.
3. **Importer** le template dans Digital.ai Release (Settings > Templates > Import).
4. **Déployer** le dossier `scripts/` à un endroit accessible par le serveur Digital.ai Release.
5. **Vérifier** que les variables globales existent sur le serveur.
6. **Pousser** les fichiers d'exemple dans votre repo GitLab de configuration et les adapter.

## Utilisation

1. Créer une release à partir du template **"AI ArgoCD GitOps Helm Deployer"**.
2. Remplir les variables de release :

   | Variable | Description | Exemple |
   |----------|-------------|---------|
   | `gitlab_config_project_id` | ID/path du projet GitLab de configuration | `my-group/gitops-config` |
   | `gitlab_config_ref` | Branche/tag | `main` |
   | `gitlab_config_components_path` | Chemin du fichier composants | `config/components.yaml` |
   | `gitlab_config_environments_path` | Chemin du fichier environnements | `config/environments.yaml` |
   | `selected_components` | Composants à déployer (liste) | `api, web` |
   | `target_environments` | Environnements cibles (liste) | `dev, staging` |
   | `argocd_target_revision` | Révision du chart | `HEAD` ou `1.2.3` |
   | `dry_run` | Mode simulation | `false` |

3. Lancer la release.

## Exemple de `config/components.yaml` (mode mixed)

```yaml
components:
  - name: api
    chart: api-service
    chart_version: "1.2.3"
    chart_repo_url: "https://gitlab.example.com/team/api-chart"
    namespace: api
    environments:
      - dev
      - staging
      - prod
    values_files:
      - values/api/base.yaml
    values_overrides:
      replicaCount: 2

  - name: web
    chart: web-app
    chart_repo_url: "https://gitlab.example.com/team/web-chart"
    namespace: web
    environments:
      - dev
      - staging
```

## Déroulement du template

1. **Discovery** : tâches natives GitLab lisent `components.yaml` et `environments.yaml` ; script Python parse et filtre selon les choix utilisateur.
2. **Pré-validation** : script Python valide la configuration ; tâche native ArgoCD teste la connexion.
3. **Déploiement** : script Python génère les manifestes ArgoCD ; tâches natives créent/syncronisent/attendent la santé.
4. **Post-déploiement** : script Python génère le rapport et envoie une notification.

## Fallback : tout en scripts Python

Si votre serveur n'a pas de task types natifs ArgoCD ou GitLab, vous pouvez utiliser la version full-Python du template. Pour cela, remplacez les tâches natives par des `xlrelease.PythonScript` appelant les fonctions de `scripts/gitlab_reader.py` et `scripts/argocd_client.py`. Un exemple de template full-Python est disponible sur demande.

## Personnalisation

- Changer les noms des variables globales dans `scripts/config_resolver.py` si nécessaire.
- Ajouter des tâches d'approbation manuelle avant les environnements sensibles (`prod`).
- Ajouter des notifications Slack/Teams dans les scripts.
- Utiliser des `ListStringVariable` pour `selected_components` avec des valeurs prédéfinies (dropdown) pour guider l'utilisateur.

## Sécurité

- Les tokens et mots de passe sont de type `PasswordVariable` dans Digital.ai Release.
- Les appels API utilisent HTTPS.
- Les credentials proviennent des variables globales du serveur ; les variables de release ne les contiennent pas.

## Limites et bonnes pratiques

- Les repos GitLab utilisés comme source de charts Helm doivent être déclarés dans ArgoCD.
- Les noms d'applications sont générés en `{component}-{environment}` ; ils doivent être valides pour Kubernetes (max 63 caractères, minuscules, alphanumérique et `-`).
- Pour la production, ajouter une phase d'approbation manuelle avant le déploiement.
- En mode `dry_run`, les tâches natives ArgoCD sont ignorées ; seuls les manifestes sont générés et affichés.

## Licence

Ce template est fourni à titre d'exemple. À adapter selon les politiques de votre organisation.
