# Digital.ai Release — Générateur Dynamique de Tâches (Étape 1)

Ce dépôt marque le démarrage de notre projet **à partir de zéro**. 

L'objectif de cette première étape est d'implémenter un script Jython ultra-simple qui :
1.  Récupère les variables saisies par l'utilisateur lors du démarrage d'une release.
2.  Génère dynamiquement **une nouvelle phase** de déploiement.
3.  Génère **automatiquement une série de tâches** (manuelles et automatisées) pour chaque application spécifiée par l'utilisateur.

---

## 🛠️ Le Code Source : `generate_deployment_tasks.py`

Le script utilise les API de bas niveau de Digital.ai Release (`phaseApi` et `taskApi`) pour manipuler la release en cours d'exécution.

### Fonctionnalités du script :
*   **Découpage dynamique** : Il prend une chaîne d'applications séparées par des virgules (ex: `web-portal, payment-api`) et la convertit en liste Python.
*   **Création de Phase** : Il crée une phase nommée `Déploiement Dynamique - [ENVIRONNEMENT]`.
*   **Génération de Tâches** : Pour chaque application de la liste, il crée :
    1.  Une tâche manuelle de déploiement (`xlrelease.Task`).
    2.  Une tâche scriptée Jython de validation (`xlrelease.ScriptTask`) et **lui injecte un code Python dynamique** spécifique à l'application.

---

## 🚀 Guide de Configuration Manuel (Étape par Étape)

Puisque vous chargez vos templates manuellement sur votre serveur Digital.ai Release via l'IHM web, voici comment mettre en place cette Étape 1 en moins de 3 minutes :

### Étape 1 : Créer le Template dans l'IHM
1.  Dans votre dossier Digital.ai, cliquez sur **Templates** -> **Add Template** -> **New Template**.
2.  Nommez le template : `Template-Generateur-Dynamique`.

### Étape 2 : Déclarer les variables de démarrage
Dans l'onglet **Variables** de votre template, ajoutez les deux variables suivantes :
1.  **`APPS_TO_DEPLOY`** (Type : String) :
    *   *Label* : `Liste des applications à déployer`
    *   *Description* : `Séparez les applications par des virgules (ex: api-gateway, auth-service)`
    *   Cochez **"Show on release start"** et **"Required"**.
2.  **`DEPLOY_ENVIRONMENT`** (Type : String) :
    *   *Label* : `Environnement de destination`
    *   *Description* : `Ex: staging, production`
    *   *Valeur par défaut* : `staging`
    *   Cochez **"Show on release start"** et **"Required"**.

### Étape 3 : Ajouter la tâche d'amorçage
1.  Dans la première phase par défaut de votre template, créez une tâche de type **Script** (Jython Script).
2.  Nommez la tâche : `Générateur de Tâches Dynamiques`.
3.  **Copiez-collez l'intégralité du contenu du fichier `generate_deployment_tasks.py`** dans l'éditeur de script.
4.  Enregistrez.

---

## 🎯 Comment tester ?

1.  Cliquez sur **New Release** à partir de votre template.
2.  Renseignez les variables :
    *   `APPS_TO_DEPLOY` = `api-gateway, auth-service, portal-web`
    *   `DEPLOY_ENVIRONMENT` = `staging`
3.  Démarrez la release.
4.  Dès que la tâche `Générateur de Tâches Dynamiques` s'exécute :
    *   Une nouvelle phase `Déploiement Dynamique - [STAGING]` va apparaître en dessous.
    *   Elle contiendra **6 tâches créées automatiquement** (2 par application) !
