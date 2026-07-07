"""
Module de lecture de fichiers depuis GitLab.
Utilisé par le template Digital.ai Release pour lire les composants et environnements.
"""

import json
import urllib.parse
import urllib.request
from typing import Any, Dict

import yaml


def read_gitlab_file(
    gitlab_url: str,
    gitlab_token: str,
    project_id: str,
    ref: str,
    file_path: str,
) -> Dict[str, Any]:
    """
    Lit un fichier YAML depuis un repository GitLab et retourne son contenu
    brut et sa version parsée.

    Args:
        gitlab_url: URL de base du serveur GitLab (ex: https://gitlab.example.com).
        gitlab_token: Token d'accès personnel ou de projet.
        project_id: ID ou path encodé du projet GitLab.
        ref: Branche, tag ou commit.
        file_path: Chemin du fichier dans le repo.

    Returns:
        Dictionnaire avec les clés 'content' (str) et 'parsed' (dict/list).
    """
    # Encodage du path et du project_id
    encoded_path = urllib.parse.quote(file_path, safe="")
    encoded_project_id = urllib.parse.quote(str(project_id), safe="")

    endpoint = (
        f"{gitlab_url.rstrip('/')}/api/v4/projects/"
        f"{encoded_project_id}/repository/files/{encoded_path}/raw"
    )
    url = f"{endpoint}?ref={urllib.parse.quote(ref, safe='')}&private_token={gitlab_token}"

    req = urllib.request.Request(
        url,
        headers={
            "PRIVATE-TOKEN": gitlab_token,
            "User-Agent": "DigitalAIRelease-ArgoGitOps/1.0",
        },
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        raw_content = response.read().decode("utf-8")

    parsed_content = yaml.safe_load(raw_content)

    return {
        "content": raw_content,
        "parsed": parsed_content,
        "source": f"{gitlab_url}/{project_id}/-/blob/{ref}/{file_path}",
    }


def list_gitlab_directory(
    gitlab_url: str,
    gitlab_token: str,
    project_id: str,
    ref: str,
    directory_path: str,
) -> list:
    """
    Liste les fichiers d'un répertoire GitLab.

    Args:
        gitlab_url: URL de base du serveur GitLab.
        gitlab_token: Token d'accès.
        project_id: ID ou path encodé du projet GitLab.
        ref: Branche, tag ou commit.
        directory_path: Chemin du répertoire dans le repo.

    Returns:
        Liste de dictionnaires décrivant les fichiers du répertoire.
    """
    encoded_project_id = urllib.parse.quote(str(project_id), safe="")
    encoded_dir = urllib.parse.quote(directory_path.strip("/"), safe="")
    endpoint = (
        f"{gitlab_url.rstrip('/')}/api/v4/projects/"
        f"{encoded_project_id}/repository/tree"
    )
    url = f"{endpoint}?path={encoded_dir}&ref={urllib.parse.quote(ref, safe='')}&recursive=false"

    req = urllib.request.Request(
        url,
        headers={
            "PRIVATE-TOKEN": gitlab_token,
            "User-Agent": "DigitalAIRelease-ArgoGitOps/1.0",
        },
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


if __name__ == "__main__":
    # Exemple d'utilisation autonome
    result = read_gitlab_file(
        gitlab_url="https://gitlab.example.com",
        gitlab_token="glpat-xxxxxxxx",
        project_id="my-group/my-gitops-project",
        ref="main",
        file_path="config/components.yaml",
    )
    print(result["parsed"])
