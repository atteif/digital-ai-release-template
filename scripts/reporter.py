"""
Générateur de rapport de déploiement.
"""

from typing import Any, Dict, List


def generate_report(deployment_plan: List[Dict[str, Any]]) -> str:
    """
    Génère un rapport textuel récapitulatif du déploiement.

    Args:
        deployment_plan: Liste des éléments du plan de déploiement.

    Returns:
        Rapport formaté en chaîne de caractères.
    """
    lines = []
    lines.append("=" * 60)
    lines.append("RAPPORT DE DÉPLOIEMENT ARGOCD GITOPS")
    lines.append("=" * 60)
    lines.append(f"Nombre total d'applications déployées: {len(deployment_plan)}")
    lines.append("")

    by_env: Dict[str, List[str]] = {}
    for item in deployment_plan:
        env = item["environment_name"]
        by_env.setdefault(env, []).append(item["application_name"])

    for env, apps in sorted(by_env.items()):
        lines.append(f"Environnement: {env}")
        for app in apps:
            lines.append(f"  - {app}")
        lines.append("")

    lines.append("Détails par application:")
    lines.append("-" * 60)
    for item in deployment_plan:
        lines.append(f"Application: {item['application_name']}")
        lines.append(f"  Composant: {item['component_name']}")
        lines.append(f"  Chart: {item['component_chart']}")
        lines.append(f"  Environnement: {item['environment_name']}")
        lines.append(f"  Cluster: {item['destination_cluster']}")
        lines.append(f"  Namespace: {item['destination_namespace']}")
        lines.append(f"  Projet ArgoCD: {item['argocd_project']}")
        if item.get("values"):
            lines.append(f"  Valeurs Helm: {item['values']}")
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    plan = [
        {
            "application_name": "api-dev",
            "component_name": "api",
            "component_chart": "mycharts/api-service",
            "environment_name": "dev",
            "destination_cluster": "in-cluster",
            "destination_namespace": "dev",
            "argocd_project": "default",
            "values": {"replicaCount": 2},
        }
    ]
    print(generate_report(plan))
