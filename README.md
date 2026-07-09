# Digital.ai Release — Template de Déploiement Dynamique, Modulaire et Multi-moteur

Ce dépôt contient la structure d'un template de déploiement hautement réutilisable, modulaire et dynamique pour **Digital.ai Release (v25.3.4)**.
Il sépare la configuration de l'orchestration (en YAML DevOps-as-Code) de la logique de script métier (en fichiers Python autonomes stockés dans `/scripts`).

Ce template supporte désormais **plusieurs moteurs de déploiement**, à commencer par **ArgoCD (GitOps)** !

---

## 📂 Structure du Projet

```text
📁 my-release-template/
├── 📄 xl-release-template.yaml     # Définition DevOps-as-Code (Phases, Variables, Conditions)
├── 📄 apply_template.py             # Script de compilation YAML et déploiement automatique via API REST
├── 📁 scripts/                      # Logique métier écrite en Python / Jython
│   ├── 🐍 1_check_build.py          # Validation des pipelines/artefacts sur GitLab
│   ├── 🐍 deploy_argocd.py          # [Nouveau] Déploiement + Synchronisation + Health Check sur ArgoCD
│   ├── 🐍 2_deploy.py               # Déploiement générique via API REST
│   ├── 🐍 3_test.py                 # Health Check générique (Polling HTTP)
│   └── 🐍 4_notify.py               # Envoi des notifications de statut (Slack/Teams)
└── 📄 README.md                     # Documentation explicative (ce fichier)
```

---

## 🤖 Fonctionnement du Multi-Moteur (ArgoCD & API Custom)

Le template utilise une variable de contrôle de release appelée `DEPLOY_TYPE`. Selon le choix de l'utilisateur ou la configuration transmise par GitLab CI :
1.  Si `DEPLOY_TYPE == 'argocd'` : 
    *   La tâche **"Déployer via ArgoCD"** est déclenchée (Script `deploy_argocd.py`).
    *   La tâche **"Déployer via API Custom"** et la tâche de **"Health Check" générique** (Phase 3) sont automatiquement **Sautées (Skipped)** car ArgoCD intègre et valide déjà lui-même l'état de santé des pods de façon native.
2.  Si `DEPLOY_TYPE == 'custom_api'` :
    *   La tâche **"Déployer via ArgoCD"** est sautée.
    *   Le script de déploiement par API REST (`2_deploy.py`) est exécuté.
    *   La boucle active de Health Check HTTP (`3_test.py`) est lancée pour s'assurer que l'application a bien démarré.

---

## 🛠️ Configuration des Variables de Dossier (Folder Variables)

Pour que ce template fonctionne, configurez les variables suivantes dans votre dossier Digital.ai Release :

### 🔑 Variables Communes :
- `${folder.GITLAB_URL}` : URL de votre GitLab (ex: `https://gitlab.com`)
- `${folder.GITLAB_TOKEN}` : Token API d'accès à GitLab
- `${folder.SLACK_WEBHOOK_URL}` : URL du webhook Slack pour notifier le statut

### ☸️ Variables ArgoCD (si utilisation de `argocd`) :
- `${folder.ARGOCD_URL}` : URL de votre serveur ArgoCD (ex: `https://argocd.mon-entreprise.com`)
- `${folder.ARGOCD_TOKEN}` : API Token d'ArgoCD (Recommandé pour l'automatisation de machine à machine)
- `${folder.ARGOCD_USER}` : Nom d'utilisateur ArgoCD (alternative si pas de Token)
- `${folder.ARGOCD_PASS}` : Mot de passe ArgoCD (alternative si pas de Token)

### 🔌 Variables API Déploiement Custom (si utilisation de `custom_api`) :
- `${folder.DEPLOY_API_URL}` : URL de l'API d'orchestration externe
- `${folder.DEPLOY_API_TOKEN}` : Token d'accès à l'API de déploiement

---

## ⚙️ Détail du Fonctionnement de l'Étape ArgoCD (`deploy_argocd.py`)

Le script de déploiement d'ArgoCD effectue les actions automatisées suivantes dans l'ordre :
1.  **Authentification résiliente** : Il vérifie si un Token API existe. Si absent, il utilise le couple Username/Password pour appeler l'API `/api/v1/session` et récupérer un jeton de session temporaire.
2.  **Déclenchement du Sync** : Appelle l'API de synchronisation d'ArgoCD (`POST /api/v1/applications/{app_name}/sync`) pour forcer ArgoCD à appliquer immédiatement le dernier état de Git (GitOps).
3.  **Surveillance Active (Polling)** : Il interroge régulièrement l'état de l'application (`GET /api/v1/applications/{app_name}`). 
    *   Il attend que le statut de synchronisation soit **`Synced`** ET que le statut de santé Kubernetes soit **`Healthy`**.
    *   Si l'application passe au statut **`Degraded`**, le script arrête immédiatement la surveillance et renvoie une erreur (`sys.exit(1)`) pour mettre la pipeline Digital.ai Release en rouge.

---

## 🚀 Guide d'Utilisation

### Étape 1 : Configurer votre Dossier parent
Modifiez la première ligne du fichier `xl-release-template.yaml` en remplaçant :
```yaml
spec:
- directory: MonFolderDeploiement
```
par le nom de votre dossier réel dans Digital.ai Release.

### Étape 2 : Compiler et Importer le Template

#### Option A : Utilisation du script autonome Python (`apply_template.py`)
Ce script compile vos fichiers Python du sous-dossier `/scripts` directement à l'intérieur du fichier YAML, puis utilise l'API de Digital.ai pour le mettre à jour.

1.  Définissez vos accès de connexion à Digital.ai Release sous forme de variables d'environnement temporaires :
    ```bash
    export XLR_URL="http://votre-serveur-digital-ai:5516"
    export XLR_USERNAME="votre-administrateur"
    export XLR_PASSWORD="votre-mot-de-passe"
    ```
2.  Exécutez le script :
    ```bash
    python apply_template.py
    ```
    Le script générera un fichier consolidé appelé `xl-release-template-compiled.yaml` et l'enverra automatiquement au serveur.

#### Option B : Utilisation de la CLI officielle `xl`
1.  Générez le fichier consolidé :
    ```bash
    python apply_template.py
    ```
2.  Appliquez-le via la CLI :
    ```bash
    xl apply -f xl-release-template-compiled.yaml
    ```
