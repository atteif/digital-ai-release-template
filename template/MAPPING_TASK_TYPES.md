# Mapping des configurations et task types Digital.ai Release

Le template `ai-release-argo-gitops-template.yaml` est maintenant configuré avec les noms exacts de votre serveur Digital.ai Release.

## Configurations partagées pré-définies

| Configuration partagée | Valeur sur le serveur | Utilisation dans le template |
|------------------------|----------------------|------------------------------|
| `gitlab_server` | `devopstc-gitlab` | Lecture GitLab via scripts Python |
| `argocdServer` | `devopstc-argocd-NPRD-INST` | Tâches natives ArgoCD (`server: "${argocdServer}"`) |

## Task types ArgoCD natifs utilisés

Les noms exacts de vos task types ArgoCD sont :

| Action dans le template | Task type utilisé |
|-------------------------|-------------------|
| Tester la connexion ArgoCD | `argocd.TestConnection` |
| Créer / Mettre à jour une application ArgoCD | `argocd.CreateApplication` |
| Synchroniser une application ArgoCD | `argocd.SyncApplication` |
| Attendre la santé d'une application ArgoCD | `argocd.WaitForHealthy` |

## Lecture GitLab : scripts Python

La lecture des fichiers `components.yaml` et `environments.yaml` se fait via des tâches `xlrelease.PythonScript` utilisant `scripts/gitlab_reader.py`. Le module `scripts/config_resolver.py` résout la configuration `gitlab_server` pour obtenir l'URL et le token GitLab.

## Attributs des task types ArgoCD

Le template utilise les attributs suivants :
- `server: "${argocdServer}"` : référence la configuration partagée ArgoCD
- `manifests: "${argocd_manifests_json}"` : manifestes générés par le script Python
- `applicationNames: "${deployment_plan_json}"` : plan de déploiement au format JSON
- `skipIfDryRun: "${dry_run}"` : condition de simulation

> **Note** : certains task types natifs ne supportent pas les attributs `skipIfDryRun` ou les listes JSON. Si c'est le cas, remplacez les tâches concernées par des tâches `xlrelease.PythonScript` appelant les fonctions de `scripts/argocd_client.py` (voir fallback ci-dessous).

## Fallback full-Python

Si un task type natif ne fonctionne pas comme attendu, vous pouvez le remplacer par une tâche Python.

### Remplacer `argocd.TestConnection`

```yaml
- name: "Vérifier la connexion ArgoCD"
  type: xlrelease.PythonScript
  description: "Teste l'authentification et la disponibilité d'ArgoCD"
  script: |
    import scripts.argocd_client as ac
    import scripts.config_resolver as cr
    ac.test_connection(
        cr.resolve_argocd_url(releaseVariables),
        cr.resolve_argocd_username(releaseVariables),
        cr.resolve_argocd_password(releaseVariables)
    )
    print("Connexion ArgoCD OK")
```

### Remplacer `argocd.CreateApplication`

```yaml
- name: "Déployer les applications ArgoCD"
  type: xlrelease.PythonScript
  description: "Crée ou met à jour les applications ArgoCD"
  script: |
    import json
    import scripts.argocd_client as ac
    import scripts.config_resolver as cr
    plan = json.loads(releaseVariables["deployment_plan_json"])
    ac.deploy_applications(
        argocd_url=cr.resolve_argocd_url(releaseVariables),
        username=cr.resolve_argocd_username(releaseVariables),
        password=cr.resolve_argocd_password(releaseVariables),
        deployment_plan=plan,
        target_revision=releaseVariables["argocd_target_revision"],
        dry_run=releaseVariables["dry_run"]
    )
```

### Remplacer `argocd.SyncApplication` + `argocd.WaitForHealthy`

```yaml
- name: "Synchroniser et attendre la santé"
  type: xlrelease.PythonScript
  description: "Déclenche la synchronisation ArgoCD et attend que les applications soient Healthy"
  script: |
    import json
    import scripts.argocd_client as ac
    import scripts.config_resolver as cr
    plan = json.loads(releaseVariables["deployment_plan_json"])
    ac.sync_and_wait(
        argocd_url=cr.resolve_argocd_url(releaseVariables),
        username=cr.resolve_argocd_username(releaseVariables),
        password=cr.resolve_argocd_password(releaseVariables),
        deployment_plan=plan,
        dry_run=releaseVariables["dry_run"]
    )
```
