# Digital.ai Release — Architecture Bootstrapper Sans Accès Administration

Cette architecture est conçue spécifiquement pour les environnements de production sécurisés où **vous n'avez pas l'accès console d'administration** pour exécuter `xl apply`.

Elle vous permet d'avoir un template Digital.ai Release **stable à 100%** (que vous configurez une seule fois via l'interface graphique standard) qui délègue l'intégralité de son intelligence et de sa logique de déploiement à vos scripts Python hébergés de manière sécurisée sur **GitLab**.

---

## 📐 Architecture de la Solution

```text
  Digital.ai Release GUI
┌────────────────────────┐
│  Template de Release   │
│  (Créé 1 seule fois)   │
│                        │
│  Tâche Script (Jython) │
│  ┌──────────────────┐  │
│  │   bootstrap.py   │  │
│  └────────┬─────────┘  │
└───────────┼────────────┘
            │
            │ 1. Télécharge les scripts à la volée via API
            ▼
┌────────────────────────────────────────────────────────┐
│                      Dépôt GitLab                      │
│                                                        │
│   ├── 📄 init.py           <-- Chargement des variables│
│   ├── 📄 main.py           <-- Orchestration principale│
│   ├── 📄 deploy_argocd.py  <-- Déploiement ArgoCD      │
│   ├── 📄 deploy_custom.py  <-- Déploiement Custom API  │
│   └── 📄 common.py         <-- Fonctions partagées     │
└────────────────────────────────────────────────────────┘
```

---

## 📦 Les Fichiers Présents dans votre Workspace

### 1. À stocker sur GitLab :
Ces fichiers doivent être déposés à la racine de la branche principale (ex: `main`) de votre projet GitLab :
*   **`init.py`** : Chargé d'extraire de façon dynamique les variables configurées au niveau du Dossier / Template Digital.ai, de les valider, et de les structurer sous forme de dictionnaire Python.
*   **`main.py`** : L'aiguilleur principal de votre déploiement. Il appelle `init.py` puis appelle le script de déploiement adapté selon votre sélection (`DEPLOY_TYPE`).
*   **`deploy_argocd.py`** : Logique de synchronisation et de surveillance active (polling) de l'application sur ArgoCD.
*   **`deploy_custom.py`** : Logique alternative pour vos déploiements par webhook / API custom.
*   **`common.py`** : Module de fonctions transverses (par exemple, notifications formatées sur Slack).

### 2. À copier dans Digital.ai Release :
*   **`bootstrap.py`** : Le chargeur d'amorçage. C'est l'unique fichier à copier-coller dans votre tâche de type Script (Jython) sur la console web de Digital.ai.

---

## 🛠️ Guide de Mise en Place Étape par Étape (Via Interface Web)

Puisque vous ne pouvez pas utiliser la console d'administration, voici comment créer votre pipeline en 5 minutes depuis l'interface web de Digital.ai Release :

### Étape 1 : Créer vos fichiers sur GitLab
Créez un dépôt GitLab (ex: `devops/deploy-orchestrator`) et déposez à la racine les fichiers :
1.  `init.py`
2.  `main.py`
3.  `deploy_argocd.py`
4.  `deploy_custom.py`
5.  `common.py`

### Étape 2 : Créer le Template dans Digital.ai Release (Interface Web)
1.  Allez dans votre **Dossier parent** (où se trouvent déjà vos Folder Variables).
2.  Cliquez sur **Templates** -> **Add Template** -> **New Template**.
3.  Nommez votre template, par exemple : `Template-Deploiement-Dynamique`.

### Étape 3 : Configurer les Variables du Template
Dans l'onglet **Variables** de votre template, ajoutez les variables suivantes :

#### A. Variables de connexion GitLab (Héritées de votre Dossier) :
*   `GITLAB_URL` (Type: String) ➔ Valeur par défaut : `${folder.GITLAB_URL}`
*   `GITLAB_TOKEN` (Type: Password) ➔ Valeur par défaut : `${folder.GITLAB_TOKEN}`
*   `GITLAB_PROJECT_ID` (Type: String) ➔ Valeur par défaut : Nom ou ID numérique de votre dépôt GitLab (ex: `devops/deploy-orchestrator`)
*   `GITLAB_BRANCH` (Type: String) ➔ Valeur par défaut : `main`

#### B. Variables de connexion ArgoCD (Héritées de votre Dossier) :
*   `ARGOCD_URL` (Type: String) ➔ Valeur par défaut : `${folder.ARGOCD_URL}`
*   `ARGOCD_TOKEN` (Type: Password) ➔ Valeur par défaut : `${folder.ARGOCD_TOKEN}`
*   `ARGOCD_USER` (Type: String) ➔ Valeur par défaut : `${folder.ARGOCD_USER}` (facultatif)
*   `ARGOCD_PASS` (Type: Password) ➔ Valeur par défaut : `${folder.ARGOCD_PASS}` (facultatif)

#### C. Variables de la Release (Demandées à l'opérateur ou passées par GitLab à l'initialisation) :
*   `APP_NAME` (Type: String, Cochez *"Show on release start"*, requis)
*   `APP_VERSION` (Type: String, Cochez *"Show on release start"*, requis)
*   `TARGET_ENVIRONMENT` (Type: String, Cochez *"Show on release start"*, Valeur : `staging`)
*   `DEPLOY_TYPE` (Type: String, Cochez *"Show on release start"*, Valeur : `argocd`)

---

### Étape 4 : Ajouter la Tâche d'Exécution
1.  Dans la vue de conception de votre template, créez une phase unique appelée `Déploiement Applicatif`.
2.  Ajoutez une tâche dans cette phase.
3.  Sélectionnez le type de tâche : **Script** (ou **Jython Script** selon la terminologie de votre version).
4.  Nommez la tâche : `Orchestrateur Python GitLab`.
5.  Ouvrez l'éditeur de script de la tâche et **collez l'intégralité du contenu du fichier `bootstrap.py`** que j'ai généré dans votre workspace.
6.  Enregistrez.

---

## 🎯 Comment fonctionne le `bootstrap.py` sous le capot ?

Lorsque votre release démarre :
1.  Le script de bootstrap s'exécute dans l'interpréteur de Digital.ai.
2.  Il utilise les variables `GITLAB_URL` et `GITLAB_TOKEN` (qu'il récupère de son contexte) pour appeler l'API GitLab.
3.  Il télécharge le code source brut de `common.py`, `init.py`, `deploy_argocd.py` et `main.py`.
4.  Il crée un dossier d'exécution virtuel en mémoire (`tempfile.mkdtemp()`) sur le serveur, écrit les fichiers téléchargés dedans et ajoute ce répertoire au `sys.path` de l'interpréteur.
5.  Il fait un simple `import main` puis `main.run()`.
6.  **`init.py`** se charge d'instancier toutes vos variables de dossier dans un objet Python propre que vos scripts consomment de façon modulaire.

---

## 💎 Avantages exceptionnels de cette approche :

1.  **Maintenance ZÉRO côté Digital.ai** : Vous n'aurez plus jamais besoin d'éditer ou de réimporter le template sur Digital.ai Release. Si vous souhaitez modifier l'enchaînement, ajouter une étape de test, ou changer la boucle de Health Check, vous modifiez simplement vos fichiers Python sur GitLab !
2.  **Versioning & Audit complet** : Tout l'historique de votre code de déploiement est versionné sur Git, avec historique des modifications et processus de Merge Requests.
3.  **Aucun privilège d'administration requis** : Vous contournez la contrainte de la ligne de commande `xl apply` tout en conservant une approche Deployment-as-Code d'excellence !
