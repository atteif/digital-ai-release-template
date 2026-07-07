# Exemple de repository GitLab GitOps

Ce dossier montre la structure attendue du repository GitLab lu par le template
Digital.ai Release.

## Structure

```
config/
  components.yaml      # Liste des composants et leurs charts Helm
  environments.yaml    # Liste des environnements cibles Kubernetes
values/
  api/base.yaml        # Valeurs Helm par défaut pour le composant api
  web/base.yaml        # Valeurs Helm par défaut pour le composant web
  worker/base.yaml     # Valeurs Helm par défaut pour le composant worker
```

## Fichiers

- `components.yaml`: définit les composants, leurs charts, versions, namespaces, et
  environnements autorisés.
- `environments.yaml`: définit les clusters Kubernetes, namespaces, et overrides
  Helm par environnement.

Ces fichiers sont lus dynamiquement par le template Digital.ai Release via l'API
GitLab et utilisés pour créer les applications ArgoCD.
