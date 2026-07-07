from typing import Any, Dict, List

# Mapping des noms de variables globales (côté serveur) vers les clés locales.
# Vous pouvez adapter ces noms si votre serveur utilise une convention différente.
GLOBAL_VAR_NAMES = {
    "gitlab_url": "gitlab.url",
    "gitlab_token": "gitlab.token",
    "argocd_url": "argocd.url",
    "argocd_username": "argocd.username",
    "argocd_password": "argocd.password",
}


def _get_variable(release_variables: Dict[str, Any], local_name: str, global_name: str) -> Any:
    """
    Récupère une variable en privilégiant la variable de release, puis la
    variable globale pré-définie sur le serveur.
    """
    # 1. Variable de release explicite (par exemple 'gitlab_config_repo_url')
    if local_name in release_variables and release_variables[local_name]:
        return release_variables[local_name]

    # 2. Variable globale Digital.ai Release (ex: 'gitlab.url')
    if global_name in release_variables and release_variables[global_name]:
        return release_variables[global_name]

    # 3. Variantes avec underscore (ex: 'gitlab_url')
    underscore_name = global_name.replace(".", "_")
    if underscore_name in release_variables and release_variables[underscore_name]:
        return release_variables[underscore_name]

    raise KeyError(
        f"Variable manquante: ni '{local_name}' ni '{global_name}' (global) "
        f"ni '{underscore_name}' n'est défini dans les variables de release."
    )


def resolve_gitlab_url(release_variables: Dict[str, Any]) -> str:
    return _get_variable(release_variables, "gitlab_config_repo_url", GLOBAL_VAR_NAMES["gitlab_url"])


def resolve_gitlab_token(release_variables: Dict[str, Any]) -> str:
    return _get_variable(release_variables, "gitlab_token", GLOBAL_VAR_NAMES["gitlab_token"])


def resolve_argocd_url(release_variables: Dict[str, Any]) -> str:
    return _get_variable(release_variables, "argocd_url", GLOBAL_VAR_NAMES["argocd_url"])


def resolve_argocd_username(release_variables: Dict[str, Any]) -> str:
    return _get_variable(release_variables, "argocd_username", GLOBAL_VAR_NAMES["argocd_username"])


def resolve_argocd_password(release_variables: Dict[str, Any]) -> str:
    return _get_variable(release_variables, "argocd_password", GLOBAL_VAR_NAMES["argocd_password"])


def resolve_list(release_variables: Dict[str, Any], variable_name: str) -> List[str]:
    """
    Résout une variable de type liste. Gère les ListStringVariable de Digital.ai
    Release (qui peuvent être une liste Python ou une chaîne JSON/comma-separated).
    """
    value = release_variables.get(variable_name)
    if value is None:
        return []

    if isinstance(value, list):
        return [str(v) for v in value if v]

    if isinstance(value, str):
        # Essaie de parser comme JSON
        import json
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return [str(v) for v in parsed if v]
        except json.JSONDecodeError:
            pass
        # Sinon, split par virgule
        return [item.strip() for item in value.split(",") if item.strip()]

    return []
