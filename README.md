# Digital.ai Release — Générateur Dynamique de Tâches GitOps (Étape 2 - Intégration Native ArgoCD)

Cette étape marque une évolution majeure et parfaitement optimisée de notre architecture pas à pas. 

Elle prend en compte une fonctionnalité clé de votre serveur Digital.ai Release (v25.3.4) : **la présence du plugin officiel ArgoCD**. 

---

## 📐 Architecture de la Solution Hybride

```text
       Digital.ai Release Web UI
┌──────────────────────────────────────┐
│  Template : "Template-Dynamique"     │
│                                      │
│  Tâche 1 : Script (Jython)           │
│  ┌────────────────────────────────┐  │
│  │  generate_deployment_tasks.py  │  │ (Copié une seule fois sur le serveur)
│  └────────────────┬───────────────┘  │
└───────────────────┼──────────────────┘
                    │
                    │ 1. Télécharge components.yaml et filtre par ENV
                    ▼
 ┌───────────────────────────────────────────────────────────────┐
 │               Si type de composant == 'argocd'                │
 │               (Méthode intégrée et prédéfinie)                │
 │                                                               │
 │  ➔ Génère instantanément et configure les tâches natives :   │
 │     - argocd.SyncApplication                                  │
 │     - argocd.WaitForStatus                                    │
 └───────────────────────────────────────────────────────────────┘
                                OR
 ┌───────────────────────────────────────────────────────────────┐
 │             Si type de composant == 'custom_api'              │
 │               (Sourcing du script sur GitLab)                 │
 │                                                               │
 │  ➔ Télécharge scripts/deploy_custom.py depuis GitLab,        │
 │     remplace les placeholders et l'injecte dans une tâche     │
 │     de type xlrelease.ScriptTask.                             │
 └───────────────────────────────────────────────────────────────┘
```

---

## 📁 Description des Fichiers de votre Workspace

### 1. À stocker sur GitLab :
Ces fichiers représentent votre "source de vérité" déclarative :
*   **`components.yaml`** : Le fichier YAML contenant la liste de vos applications, leur type (`argocd` ou `custom_api`), et les environnements cibles autorisés.
*   **`scripts/deploy_custom.py`** : Script Python d'exécution pour vos webhooks APIs contenant des placeholders (`{{APP_NAME}}`, `{{DEPLOY_URL}}`, `{{TARGET_ENV}}`).

### 2. À copier dans Digital.ai Release (Interface Web) :
*   **`generate_deployment_tasks.py`** : Votre unique script d'amorçage à coller dans votre tâche de préparation. Il gère l'orchestration, le parsing de l'inventaire YAML, la création des phases, et l'instanciation des tâches (natives ou scriptées).

---

## ⚙️ Comment fonctionne la génération dynamique ?

Lorsqu'une release est créée pour l'environnement **PRODUCTION** :
1.  Le script d'amorçage télécharge `components.yaml` de GitLab.
2.  Il analyse l'inventaire déclaratif et trouve 3 applications à déployer pour l'environnement `production`.
3.  Pour les applications de type **`argocd`** (`payment-service` et `auth-service`) :
    *   Le script utilise l'API native `taskApi.newTask` pour créer directement des tâches officielles du plugin ArgoCD : **`argocd.SyncApplication`** et **`argocd.WaitForStatus`**.
    *   Il leur affecte directement la configuration partagée de votre serveur ArgoCD via le paramètre `server` (`ARGOCD_SERVER`).
    *   **Zéro script API REST à maintenir côté Python.** L'intégration est 100% native, avec barres de progression graphiques et états de santé K8s visibles dans l'IHM.
4.  Pour l'application de type **`custom_api`** (`portal-web`) :
    *   Le script crée une tâche de type script automatisé (`xlrelease.ScriptTask`).
    *   Il télécharge le script `deploy_custom.py` depuis GitLab, remplace les placeholders (ex: `{{DEPLOY_URL}}` par l'URL cible), et injecte le code final dans la tâche.

---

## 🛠️ Guide de Configuration Étape par Étape

### Étape 1 : Publier les fichiers sur GitLab
Poussez les fichiers suivants à la racine de votre dépôt GitLab :
1.  `components.yaml`
2.  `scripts/deploy_custom.py`

### Étape 2 : Déclarer les Variables sur votre Template Digital.ai
Dans l'onglet **Variables** de votre template existant :

#### A. Variables de connexion GitLab (Héritées de votre Dossier) :
*   `GITLAB_URL` (String) ➔ Valeur par défaut : `${folder.GITLAB_URL}`
*   `GITLAB_TOKEN` (Password) ➔ Valeur par défaut : `${folder.GITLAB_TOKEN}`
*   `GITLAB_PROJECT_ID` (String) ➔ Valeur : `devops/deploy-orchestrator` (votre dépôt)
*   `GITLAB_BRANCH` (String) ➔ Valeur par défaut : `main`

#### B. Variables de connexion aux outils (Héritées de votre Dossier / Configuration Partagée) :
*   `ARGOCD_SERVER` (Shared Configuration / Server) ➔ Réfère à votre serveur ArgoCD préconfiguré dans le dossier (ex : `${folder.ArgoCD-Server}`).
*   `DEPLOY_API_TOKEN` (Password) ➔ Valeur par défaut : `${folder.DEPLOY_API_TOKEN}`

#### C. Variable de démarrage de la Release :
*   `DEPLOY_ENVIRONMENT` (String, Cochez *Show on release start*, Requis) ➔ Valeur par défaut : `staging`

---

### Étape 3 : Coller le code d'amorçage
1.  Créez une phase initiale appelée `Initialisation`.
2.  Ajoutez une tâche de type **Script (Jython)** nommée `Générateur GitOps`.
3.  **Copiez-collez l'intégralité du contenu du fichier `generate_deployment_tasks.py`** dans l'éditeur de script de cette tâche.

---

## 🧪 Scénarios de tests à essayer

1.  **Test 1 (Staging)** : Démarrez une release en saisissant `DEPLOY_ENVIRONMENT = staging`.
    *   *Résultat attendu* : Le script va générer automatiquement une phase `Déploiement Continu - [STAGING]` contenant **4 tâches natives ArgoCD** :
        *   `ArgoCD Sync - payment-service` (native `argocd.SyncApplication`)
        *   `ArgoCD Wait - payment-service` (native `argocd.WaitForStatus`)
        *   `ArgoCD Sync - auth-service` (native `argocd.SyncApplication`)
        *   `ArgoCD Wait - auth-service` (native `argocd.WaitForStatus`)
2.  **Test 2 (Production)** : Démarrez une release en saisissant `DEPLOY_ENVIRONMENT = production`.
    *   *Résultat attendu* : Le script génère une phase contenant **5 tâches** :
        *   Les 4 tâches natives d'ArgoCD (`payment-service` et `auth-service`).
        *   **1 tâche Script Python** (`Déployer portal-web (API Custom)`) dont le code d'exécution a été sourcé dynamiquement de GitLab et paramétré pour l'API de Production !
