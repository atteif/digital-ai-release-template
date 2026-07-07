"""
Planificateur de déploiement.
Construit la matrice composants x environnements à déployer via ArgoCD.
Filtre selon les composants et environnements sélectionnés par l'utilisateur.
"""

from typing import Any, Dict, List, Optional


def build_deployment_plan(
    components: Dict[str, Any],
    environments: Dict[str, Any],
    selected_components: Optional[List[str]] = None,
    selected_environments: Optional[List[str]] = None,
    default_gitlab_url: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Construit le plan de déploiement à partir des fichiers de configuration
    lus depuis GitLab, en filtrant les composants et environnements sélectionnés.

    Args:
        components: Contenu parsé de components.yaml.
        environments: Contenu parsé de environments.yaml.
        selected_components: Noms des composants à déployer (None => tous).
        selected_environments: Noms des environnements cibles (None => tous).
        default_gitlab_url: URL GitLab par défaut si un composant n'a pas de
            chart_repo_url spécifique.

    Returns:
        Liste de dictionnaires, un par combinaison composant/environnement retenue.
    """
    plan = []
    components_list = components.get("components", [])
    environments_list = environments.get("environments", [])

    selected_components_set = set(selected_components) if selected_components else None
    selected_environments_set = set(selected_environments) if selected_environments else None

    for component in components_list:
        component_name = component["name"]

        # Filtrage par composant sélectionné
        if selected_components_set and component_name not in selected_components_set:
            continue

        component_chart = component.get("chart", component_name)
        component_chart_version = component.get("chart_version", None)
        component_namespace = component.get("namespace", component_name)
        component_values_paths = component.get("values_files", [])
        component_values_overrides = component.get("values_overrides", {})
        component_enabled_envs = component.get("environments", [])
        # Repo GitLab spécifique au composant (mixed mode)
        component_chart_repo_url = component.get("chart_repo_url", default_gitlab_url)

        for env in environments_list:
            env_name = env["name"]

            # Filtrage par environnement sélectionné
            if selected_environments_set and env_name not in selected_environments_set:
                continue

            # Si le composant liste des environnements spécifiques, on filtre
            if component_enabled_envs and env_name not in component_enabled_envs:
                continue

            env_cluster = env.get("cluster", "in-cluster")
            env_namespace = env.get("namespace", component_namespace)
            env_helm_values = env.get("helm_values", {})
            env_annotations = env.get("annotations", {})
            env_labels = env.get("labels", {})
            env_project = env.get("argocd_project", "default")

            # Fusion des overrides: environnement > composant
            merged_values = dict(component_values_overrides)
            merged_values.update(env_helm_values)

            app_name = f"{component_name}-{env_name}"

            plan.append(
                {
                    "application_name": app_name,
                    "component_name": component_name,
                    "component_chart": component_chart,
                    "component_chart_version": component_chart_version,
                    "chart_repo_url": component_chart_repo_url,
                    "environment_name": env_name,
                    "destination_cluster": env_cluster,
                    "destination_namespace": env_namespace,
                    "argocd_project": env_project,
                    "values_files": component_values_paths,
                    "values": merged_values,
                    "annotations": env_annotations,
                    "labels": env_labels,
                }
            )

    return plan


def filter_plan_by_environment(
    plan: List[Dict[str, Any]],
    environment_name: str,
) -> List[Dict[str, Any]]:
    """
    Filtre le plan de déploiement pour un environnement donné.
    """
    return [item for item in plan if item["environment_name"] == environment_name]


def filter_plan_by_component(
    plan: List[Dict[str, Any]],
    component_name: str,
) -> List[Dict[str, Any]]:
    """
    Filtre le plan de déploiement pour un composant donné.
    """
    return [item for item in plan if item["component_name"] == component_name]


if __name__ == "__main__":
    components = {
        "components": [
            {
                "name": "api",
                "chart": "api-service",
                "chart_repo_url": "https://gitlab.example.com/group/api-chart",
                "namespace": "api",
                "environments": ["dev", "staging"],
                "values_files": ["values/base.yaml"],
                "values_overrides": {"replicaCount": 2},
            },
            {
                "name": "web",
                "chart": "web-app",
                "chart_repo_url": "https://gitlab.example.com/group/web-chart",
                "namespace": "web",
                "values_files": ["values/base.yaml"],
                "values_overrides": {},
            },
        ]
    }
    environments = {
        "environments": [
            {"name": "dev", "cluster": "in-cluster", "namespace": "dev"},
            {"name": "staging", "cluster": "staging-cluster", "namespace": "staging"},
        ]
    }
    print(build_deployment_plan(components, environments, selected_components=["api"]))
