"""
Client ArgoCD pour créer, synchroniser et surveiller des applications.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List


def _get_auth_token(argocd_url: str, username: str, password: str) -> str:
    """
    Authentifie auprès d'ArgoCD et retourne le token JWT.
    """
    endpoint = f"{argocd_url.rstrip('/')}/api/v1/session"
    data = json.dumps({"username": username, "password": password}).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "DigitalAIRelease-ArgoGitOps/1.0",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))
        return result["token"]


def _api_request(
    argocd_url: str,
    token: str,
    path: str,
    method: str = "GET",
    data: bytes = None,
    params: Dict[str, str] = None,
) -> Dict[str, Any]:
    """
    Effectue une requête API ArgoCD avec gestion du token JWT.
    """
    url = f"{argocd_url.rstrip('/')}/api/v1{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "DigitalAIRelease-ArgoGitOps/1.0",
    }

    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode("utf-8")) if response.status != 204 else {}
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8")
        raise RuntimeError(f"ArgoCD API error {exc.code}: {error_body}") from exc


def test_connection(argocd_url: str, username: str, password: str) -> None:
    """
    Vérifie la connexion à ArgoCD en récupérant les informations du compte.
    """
    token = _get_auth_token(argocd_url, username, password)
    result = _api_request(argocd_url, token, "/account")
    print(f"Connexion ArgoCD OK - utilisateur: {result.get('username', 'N/A')}")


def build_application_manifest(
    item: Dict[str, Any],
    target_revision: str,
) -> Dict[str, Any]:
    """
    Construit le manifeste Application ArgoCD pour un chart Helm.
    """

    app_name = item["application_name"]
    chart_repo_url = item.get("chart_repo_url")
    if not chart_repo_url:
        raise ValueError(f"chart_repo_url manquant pour l'application {app_name}")

    chart = item["component_chart"]
    chart_version = item.get("component_chart_version")
    values_files = item.get("values_files", [])
    values = item.get("values", {})
    annotations = item.get("annotations", {})
    labels = item.get("labels", {})
    destination_cluster = item["destination_cluster"]
    destination_namespace = item["destination_namespace"]
    argocd_project = item["argocd_project"]

    source = {
        "repoURL": chart_repo_url,
        "targetRevision": target_revision,
        "chart": chart,
        "helm": {
            "releaseName": app_name,
            "valueFiles": values_files,
            "values": json.dumps(values) if values else "",
        },
    }

    if chart_version:
        source["targetRevision"] = chart_version

    metadata = {
        "name": app_name,
        "namespace": "argocd",
        "annotations": annotations,
        "labels": labels,
    }

    spec = {
        "project": argocd_project,
        "source": source,
        "destination": {
            "server": destination_cluster,
            "namespace": destination_namespace,
        },
        "syncPolicy": {
            "automated": {
                "prune": True,
                "selfHeal": True,
            },
            "syncOptions": ["CreateNamespace=true"],
        },
    }

    return {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "Application",
        "metadata": metadata,
        "spec": spec,
    }


def deploy_applications(
    argocd_url: str,
    username: str,
    password: str,
    deployment_plan: List[Dict[str, Any]],
    target_revision: str,
    dry_run: bool = False,
) -> None:
    """
    Crée ou met à jour les applications ArgoCD selon le plan de déploiement.
    Chaque application peut pointer vers un repo GitLab spécifique (mixed mode).
    """
    token = _get_auth_token(argocd_url, username, password)

    for item in deployment_plan:
        app_name = item["application_name"]
        chart_repo_url = item.get("chart_repo_url")
        if not chart_repo_url:
            raise ValueError(f"chart_repo_url manquant pour l'application {app_name}")

        manifest = build_application_manifest(
            item=item,
            target_revision=target_revision,
        )

        if dry_run:
            print(f"[DRY-RUN] Application {app_name} serait créée/mise à jour:")
            print(json.dumps(manifest, indent=2))
            continue

        # Vérifier si l'application existe déjà
        try:
            existing = _api_request(argocd_url, token, f"/applications/{app_name}")
        except RuntimeError as exc:
            # L'application n'existe probablement pas (404)
            if "404" in str(exc):
                existing = None
            else:
                raise

        if existing and existing.get("metadata", {}).get("name") == app_name:
            print(f"Application {app_name} existe déjà, mise à jour...")
            _api_request(
                argocd_url,
                token,
                f"/applications/{app_name}",
                method="PUT",
                data=json.dumps({"application": manifest}).encode("utf-8"),
            )
        else:
            print(f"Création de l'application {app_name}...")
            _api_request(
                argocd_url,
                token,
                "/applications",
                method="POST",
                data=json.dumps({"application": manifest}).encode("utf-8"),
            )

        print(f"Application {app_name} déployée avec succès depuis {chart_repo_url}")


def sync_and_wait(
    argocd_url: str,
    username: str,
    password: str,
    deployment_plan: List[Dict[str, Any]],
    dry_run: bool = False,
    timeout: int = 600,
    poll_interval: int = 10,
) -> None:
    """
    Déclenche la synchronisation des applications ArgoCD et attend qu'elles
    soient dans l'état 'Healthy' et 'Synced'.
    """
    if dry_run:
        print("[DRY-RUN] Synchronisation et attente ignorées")
        return

    token = _get_auth_token(argocd_url, username, password)
    app_names = [item["application_name"] for item in deployment_plan]

    for app_name in app_names:
        print(f"Synchronisation de {app_name}...")
        _api_request(
            argocd_url,
            token,
            f"/applications/{app_name}/sync",
            method="POST",
            data=json.dumps({}).encode("utf-8"),
        )

    deadline = time.time() + timeout
    pending = set(app_names)

    while pending and time.time() < deadline:
        still_pending = set()
        for app_name in pending:
            app = _api_request(argocd_url, token, f"/applications/{app_name}")
            status = app.get("status", {})
            health = status.get("health", {}).get("status", "Unknown")
            sync = status.get("sync", {}).get("status", "Unknown")
            print(f"  {app_name}: health={health}, sync={sync}")

            if health == "Healthy" and sync == "Synced":
                continue
            still_pending.add(app_name)

        pending = still_pending
        if pending:
            time.sleep(poll_interval)

    if pending:
        raise TimeoutError(
            f"Les applications suivantes n'ont pas atteint l'état Healthy/Synced: {pending}"
        )

    print("Toutes les applications sont Healthy et Synced")


if __name__ == "__main__":
    # Test de connexion autonome
    test_connection("https://argocd.example.com", "admin", "password")
