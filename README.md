# Template Digital.ai Release - ArgoCD GitOps Helm Deployer

Template réutilisable pour Digital.ai Release (anciennement XebiaLabs XL Release)
pour déployer des composants Kubernetes via ArgoCD en utilisant des charts Helm.

## Objectifs

- Lire les composants et environnements depuis un repository GitLab.
- Générer dynamiquement les applications ArgoCD.
- Déployer, synchroniser et surveiller les applications.
- Générer un rapport de déploiement.
- Utiliser les variables de configuration globales de Digital.ai Release.

## Architecture

```
Digital.ai Release
        │
        │ (API GitLab)
        ▼
Repository GitLab GitOps
  ├── config/components.yaml
  ├── config/environments.yaml
  └── values/*.yaml
        │
        │ (API ArgoCD)
        ▼
ArgoCD ──► Kubernetes (Helm charts)
```

## Contenu du projet

```
digital-ai-release-template/
├── template/
│   └── ai-release-argo-gitops-template.yaml   # Template XL Release
├── scripts/
│   ├── gitlab_reader.py                       # Lecture GitLab
│   ├── deployment_planner.py                  # Planification
│   ├── argocd_client.py                     # Client ArgoCD
│   ├── validator.py                           # Validation
│   └── reporter.py                            # Rapport
├── config/
│   └── global-variables.yaml                  # Variables globales suggérées
├── examples/gitlab-repo/
│   ├── config/components.yaml
│   ├── config/environments.yaml
│   └── README.md
└── README.md
```

## Prérequis

### Digital.ai Release

- Serveur Digital.ai Release configuré avec les variables globales suivantes:
  - `gitlab.url`
  - `gitlab.token`
  - `gitlab.default_project_id`
  - `argocd.url`
  - `argocd.username`
  - `argocd.password`
  - `argocd.helm.repo_url`

- Accès Python activé dans les tâches XL Release (type `xlrelease.PythonScript`).

### GitLab

- Projet GitLab contenant les fichiers `config/components.yaml` et
  `config/environments.yaml`.
- Token d'accès avec les permissions `read_repository` et `read_api`.

### ArgoCD

- Serveur ArgoCD accessible depuis Digital.ai Release.
- Compte avec les droits de créer/mettre à jour des applications et des projets.
- Repository Helm configuré dans ArgoCD.

## Installation

1. Copier le fichier `template/ai-release-argo-gitops-template.yaml` dans le
   dossier de templates de Digital.ai Release, ou l'importer via l'interface.

2. Copier le dossier `scripts/` dans le répertoire accessible par le serveur
   Digital.ai Release (par exemple, dans le dossier de configuration ou via
   un volume partagé). Les scripts Python sont exécutés par les tâches
   `xlrelease.PythonScript` du template.

3. Configurer les variables globales dans Digital.ai Release:
   - Settings > Configuration
   - Créer les variables listées dans `config/global-variables.yaml`.

4. Lier les variables globales aux variables du template, ou laisser les
   valeurs par défaut du template pointer vers les variables globales.

5. Adapter les fichiers d'exemple dans `examples/gitlab-repo/` et les pousser
   dans votre repository GitLab.

## Utilisation

1. Créer une nouvelle release à partir du template
   **"AI ArgoCD GitOps Helm Deployer"**.

2. Remplir les variables de release:
   - `gitlab_project_id` (optionnel si défini globalement)
   - `gitlab_repo_ref` (par défaut `main`)
   - `gitlab_components_path` (par défaut `config/components.yaml`)
   - `gitlab_environments_path` (par défaut `config/environments.yaml`)
   - `argocd_target_revision` (par défaut `HEAD`)
   - `dry_run` (true/false)

3. Démarrer la release.

## Déroulement du template

1. **Discovery**:
   - Lecture de `components.yaml` depuis GitLab.
   - Lecture de `environments.yaml` depuis GitLab.
   - Génération de la matrice de déploiement.

2. **Pré-validation**:
   - Validation des fichiers de configuration.
   - Test de connexion ArgoCD.

3. **Déploiement ArgoCD**:
   - Création ou mise à jour des applications ArgoCD.
   - Synchronisation et attente de l'état Healthy/Synced.

4. **Post-déploiement**:
   - Génération du rapport.
   - Notification des équipes.

## Personnalisation

- Modifier les fichiers `components.yaml` et `environments.yaml` dans GitLab pour
  ajouter/supprimer des composants ou environnements sans toucher au template.
- Adapter les scripts Python pour ajouter des règles métier, des notifications
  Slack/Teams, ou des intégrations supplémentaires.
- Ajouter des phases de tests, d'approbations, ou de rollbacks dans le template.

## Sécurité

- Les tokens et mots de passe sont toujours de type `PasswordVariable` dans
  Digital.ai Release.
- Les appels API utilisent HTTPS.
- Les credentials sont récupérés depuis les variables globales de configuration.

## Limites et bonnes pratiques

- Le template suppose que les charts Helm sont disponibles dans le repository
  Helm configuré dans ArgoCD.
- Les noms d'applications ArgoCD sont générés en `{component}-{environment}`;
  vérifier qu'ils respectent les contraintes de nommage Kubernetes.
- Pour les environnements de production, ajouter des tâches d'approbation
  manuelle avant le déploiement.

## Licence

Ce template est fourni à titre d'exemple. À adapter selon les politiques de
votre organisation.
