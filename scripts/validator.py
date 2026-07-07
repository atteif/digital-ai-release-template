"""
Validateur des fichiers de configuration GitLab.
"""

from typing import Any, Dict


class ValidationError(Exception):
    """Exception levée lorsque la validation échoue."""


REQUIRED_COMPONENT_FIELDS = ["name"]
REQUIRED_ENVIRONMENT_FIELDS = ["name"]


def validate_components(components: Dict[str, Any]) -> None:
    """
    Valide la structure du fichier components.yaml.
    """
    if not isinstance(components, dict):
        raise ValidationError("Le fichier components.yaml doit être un dictionnaire")

    components_list = components.get("components")
    if not isinstance(components_list, list):
        raise ValidationError("Le fichier components.yaml doit contenir une clé 'components' (liste)")

    if not components_list:
        raise ValidationError("La liste des composants est vide")

    seen_names = set()
    for idx, component in enumerate(components_list):
        if not isinstance(component, dict):
            raise ValidationError(f"Le composant #{idx} doit être un dictionnaire")

        for field in REQUIRED_COMPONENT_FIELDS:
            if field not in component:
                raise ValidationError(f"Le composant #{idx} manque le champ obligatoire '{field}'")

        name = component["name"]
        if name in seen_names:
            raise ValidationError(f"Nom de composant dupliqué: {name}")
        seen_names.add(name)

        if "chart" in component and not isinstance(component["chart"], str):
            raise ValidationError(f"Le champ 'chart' du composant {name} doit être une chaîne")

        if "namespace" in component and not isinstance(component["namespace"], str):
            raise ValidationError(f"Le champ 'namespace' du composant {name} doit être une chaîne")


def validate_environments(environments: Dict[str, Any]) -> None:
    """
    Valide la structure du fichier environments.yaml.
    """
    if not isinstance(environments, dict):
        raise ValidationError("Le fichier environments.yaml doit être un dictionnaire")

    envs_list = environments.get("environments")
    if not isinstance(envs_list, list):
        raise ValidationError("Le fichier environments.yaml doit contenir une clé 'environments' (liste)")

    if not envs_list:
        raise ValidationError("La liste des environnements est vide")

    seen_names = set()
    for idx, env in enumerate(envs_list):
        if not isinstance(env, dict):
            raise ValidationError(f"L'environnement #{idx} doit être un dictionnaire")

        for field in REQUIRED_ENVIRONMENT_FIELDS:
            if field not in env:
                raise ValidationError(f"L'environnement #{idx} manque le champ obligatoire '{field}'")

        name = env["name"]
        if name in seen_names:
            raise ValidationError(f"Nom d'environnement dupliqué: {name}")
        seen_names.add(name)


def validate_deployment_plan(
    components: Dict[str, Any],
    environments: Dict[str, Any],
) -> None:
    """
    Valide les composants et environnements, et vérifie la cohérence entre eux.
    """
    validate_components(components)
    validate_environments(environments)

    env_names = {env["name"] for env in environments.get("environments", [])}

    for component in components.get("components", []):
        allowed_envs = component.get("environments")
        if allowed_envs is not None:
            if not isinstance(allowed_envs, list):
                raise ValidationError(
                    f"Le composant {component['name']} doit avoir 'environments' sous forme de liste"
                )
            for env in allowed_envs:
                if env not in env_names:
                    raise ValidationError(
                        f"Le composant {component['name']} référence un environnement inconnu: {env}"
                    )

    print("Validation des fichiers de configuration OK")


if __name__ == "__main__":
    components = {
        "components": [
            {"name": "api", "chart": "mycharts/api-service", "environments": ["dev"]},
        ]
    }
    environments = {
        "environments": [
            {"name": "dev"},
        ]
    }
    validate_deployment_plan(components, environments)
