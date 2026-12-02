"""Deploy Prompt Gym to a free Hugging Face Space (permanent public URL).

Usage (PowerShell):
    pip install huggingface_hub
    $env:HF_TOKEN = "hf_xxx"          # token with write access, from https://huggingface.co/settings/tokens
    python deploy/huggingface/deploy_space.py

The script creates (or reuses) a public Docker Space named "prompt-gym",
uploads the app files, pushes the Gemini key as a Space secret, and prints
the permanent URL: https://<username>-prompt-gym.hf.space

Nothing secret is ever printed or committed: the key is read from .env and
sent straight to the Space's secret store over HTTPS.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPACE_NAME = os.getenv("SPACE_NAME", "prompt-gym")

REQUIRED_FILES = [
    "app.py",
    "requirements.txt",
    "Dockerfile",
]
REQUIRED_DIRS = ["templates", "static"]


def read_env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    env_path = ROOT / ".env"
    if not env_path.exists():
        return values
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def main() -> int:
    try:
        from huggingface_hub import HfApi
    except ImportError:
        print("Missing dependency. Run: pip install huggingface_hub")
        return 1

    token = os.getenv("HF_TOKEN", "").strip()
    if not token:
        print("Set HF_TOKEN first: get one at https://huggingface.co/settings/tokens")
        print('PowerShell:  $env:HF_TOKEN = "hf_..."')
        return 1

    local_env = read_env_file()
    gemini_key = os.getenv("GEMINI_API_KEY") or local_env.get("GEMINI_API_KEY", "")
    gemini_model = (
        os.getenv("GEMINI_MODEL")
        or local_env.get("GEMINI_MODEL", "")
        or "gemini-3.5-flash-lite"
    )
    if not gemini_key or "your" in gemini_key.lower():
        print("No real GEMINI_API_KEY found in .env — add it first.")
        return 1

    missing = [name for name in REQUIRED_FILES if not (ROOT / name).exists()]
    missing += [name for name in REQUIRED_DIRS if not (ROOT / name).is_dir()]
    if missing:
        print(f"Missing files: {', '.join(missing)}")
        return 1

    api = HfApi(token=token)
    user = api.whoami()["name"]
    repo_id = f"{user}/{SPACE_NAME}"
    print(f"Creating or reusing Space: {repo_id}")

    api.create_repo(
        repo_id=repo_id,
        repo_type="space",
        space_sdk="docker",
        private=False,
        exist_ok=True,
    )

    # Space card: README.md at the Space root must carry the YAML frontmatter.
    api.upload_file(
        path_or_fileobj=str(ROOT / "deploy" / "huggingface" / "README.md"),
        path_in_repo="README.md",
        repo_id=repo_id,
        repo_type="space",
    )

    for name in REQUIRED_FILES:
        print(f"Uploading {name}")
        api.upload_file(
            path_or_fileobj=str(ROOT / name),
            path_in_repo=name,
            repo_id=repo_id,
            repo_type="space",
        )

    for folder in REQUIRED_DIRS:
        print(f"Uploading {folder}/")
        api.upload_folder(
            folder_path=str(ROOT / folder),
            path_in_repo=folder,
            repo_id=repo_id,
            repo_type="space",
            ignore_patterns=["__pycache__/*", "*.pyc"],
        )

    print("Setting Space secrets")
    api.add_space_secret(repo_id=repo_id, key="GEMINI_API_KEY", value=gemini_key)
    api.add_space_secret(repo_id=repo_id, key="GEMINI_MODEL", value=gemini_model)

    url = f"https://{user.lower()}-{SPACE_NAME}.hf.space"
    print("\nDone. Permanent URL (first build takes 2-5 minutes):")
    print(f"  {url}")
    print(f"  https://huggingface.co/spaces/{repo_id}")
    print(
        "\nCheck build status at the Space page. After the build finishes, open "
        "the URL above — it stays online without this PC."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
