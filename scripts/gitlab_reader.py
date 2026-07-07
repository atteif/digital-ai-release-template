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
