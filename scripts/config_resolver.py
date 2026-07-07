"""
Résolution des variables de configuration Digital.ai Release.

Ce module centralise l'accès aux configurations partagées et variables globales
pré-définies sur le serveur Digital.ai Release.

Noms attendus (configurables selon votre serveur):
  - gitlab_server : configuration partagée GitLab (ex: 'devopstc-gitlab')
  - argocdServer  : configuration partagée ArgoCD (ex: 'devopstc-argocd-NPRD-INST')

Si les configurations partagées ne sont pas accessibles en tant qu'objets dans
les scripts Python, le module fallback sur les variables globales classiques:
  - gitlab.url, gitlab.token
  - argocd.url, argocd.username, argocd.password
"""

from typing import Any, Dict, List, Tuple

# Mapping des noms de configurations partagées / variables globales (côté serveur).
# Vous pouvez adapter ces noms si votre serveur utilise une convention différente.
SHARED_CONFIG_NAMES = {
    "gitlab": "gitlab_server",
    "argocd": "argocdServer",
}

GLOBAL_VAR_NAMES = {
    "gitlab_url": "gitlab.url",
    "gitlab_token": "gitlab.token",
    "argocd_url": "argocd.url",
    "argocd_username": "argocd.username",
    "argocd_password": "argocd.password",
}


def _get_raw_variable(release_variables: Dict[str, Any], name: str) -> Any:
    """Récupère une variable brute si elle existe et n'est pas vide."""
    value = release_variables.get(name)
    if value is None or value == "":
        return None
    return value


def _extract_from_shared_config(shared_config: Any, *field_names: str) -> Any:
    """
    Tente d'extraire une valeur depuis une configuration partagée Digital.ai Release.
    La configuration peut être un objet Python, un dict, ou avoir des getters.
    """
    if shared_config is None:
        return None

    # Si c'est un dict
    if isinstance(shared_config, dict):
        for field in field_names:
            if field in shared_config and shared_config[field]:
                return shared_config[field]
        return None

    # Si c'est un objet avec des attributs
    for field in field_names:
        try:
            value = getattr(shared_config, field, None)
            if value:
                return value
        except Exception:
            continue

    # Si c'est un objet avec des méthodes getXxx
    method_candidates = []
    for field in field_names:
        method_name = f"get{field[0].upper()}{field[1:]}"
        method_candidates.append(method_name)
        method_name_alt = f"get_{field}"
        method_candidates.append(method_name_alt)
    for method_name in method_candidates:
        try:
            method = getattr(shared_config, method_name, None)
            if callable(method):
                value = method()
                if value:
                    return value
        except Exception:
            continue

    return None


def _resolve_credential(
    release_variables: Dict[str, Any],
    shared_config_name: str,
    shared_config_fields: List[str],
    global_var_name: str,
    local_var_name: str,
) -> Any:
    """
    Résolution en cascade :
    1. Variable de release explicite
    2. Configuration partagée Digital.ai Release
    3. Variable globale classique
    """
    # 1. Variable de release explicite
    local_value = _get_raw_variable(release_variables, local_var_name)
    if local_value is not None:
        return local_value

    # 2. Configuration partagée
    shared_config = _get_raw_variable(release_variables, shared_config_name)
    if shared_config is not None:
        value = _extract_from_shared_config(shared_config, *shared_config_fields)
        if value is not None:
            return value

    # 3. Variable globale classique
    global_value = _get_raw_variable(release_variables, global_var_name)
    if global_value is not None:
        return global_value

    # 4. Variante avec underscore
    underscore_name = global_var_name.replace(".", "_")
    underscore_value = _get_raw_variable(release_variables, underscore_name)
    if underscore_value is not None:
        return underscore_value

    raise KeyError(
        f"Variable manquante: ni '{local_var_name}', ni la configuration partagée "
        f"'{shared_config_name}', ni '{global_var_name}' ne sont définis."
    )


def resolve_gitlab_config(release_variables: Dict[str, Any]) -> Dict[str, str]:
    """
    Résout la configuration GitLab complète (URL + token).
    """
    return {
        "url": _resolve_credential(
            release_variables,
            SHARED_CONFIG_NAMES["gitlab"],
            ["url", "apiUrl", "serverUrl"],
            GLOBAL_VAR_NAMES["gitlab_url"],
            "gitlab_config_repo_url",
        ),
        "token": _resolve_credential(
            release_variables,
            SHARED_CONFIG_NAMES["gitlab"],
            ["token", "apiToken", "privateToken", "password"],
            GLOBAL_VAR_NAMES["gitlab_token"],
            "gitlab_token",
        ),
    }


def resolve_gitlab_url(release_variables: Dict[str, Any]) -> str:
    return resolve_gitlab_config(release_variables)["url"]


def resolve_gitlab_token(release_variables: Dict[str, Any]) -> str:
    return resolve_gitlab_config(release_variables)["token"]


def resolve_argocd_config(release_variables: Dict[str, Any]) -> Dict[str, str]:
    """
    Résout la configuration ArgoCD complète (URL + username + password).
    """
    return {
        "url": _resolve_credential(
            release_variables,
            SHARED_CONFIG_NAMES["argocd"],
            ["url", "serverUrl"],
            GLOBAL_VAR_NAMES["argocd_url"],
            "argocd_url",
        ),
        "username": _resolve_credential(
            release_variables,
            SHARED_CONFIG_NAMES["argocd"],
            ["username", "userName", "login"],
            GLOBAL_VAR_NAMES["argocd_username"],
            "argocd_username",
        ),
        "password": _resolve_credential(
            release_variables,
            SHARED_CONFIG_NAMES["argocd"],
            ["password", "token", "apiToken", "authToken"],
            GLOBAL_VAR_NAMES["argocd_password"],
            "argocd_password",
        ),
    }


def resolve_argocd_url(release_variables: Dict[str, Any]) -> str:
    return resolve_argocd_config(release_variables)["url"]


def resolve_argocd_username(release_variables: Dict[str, Any]) -> str:
    return resolve_argocd_config(release_variables)["username"]


def resolve_argocd_password(release_variables: Dict[str, Any]) -> str:
    return resolve_argocd_config(release_variables)["password"]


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
