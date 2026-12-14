"""Hugging Face Space を作り（なければ）、コードを上げ、秘密の値を設定する。
使い方: docker で python:3.13-slim を起動し、MyeGPT フォルダを /w に置いて実行する。"""
import os, shutil, sys, tempfile
from huggingface_hub import HfApi

def read_env(path):
    out = {}
    for line in open(path, encoding="utf-8-sig"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out

root = "/w"
env = {**read_env(f"{root}/local/.env"), **read_env(f"{root}/local/.env.neon")}
token = read_env(f"{root}/local/.env.hf")["HF_TOKEN"]
api = HfApi(token=token)
user = api.whoami()["name"]
repo = f"{user}/myegpt"
url = f"https://{user}-myegpt.hf.space"
print("space:", repo, url)

api.create_repo(repo, repo_type="space", space_sdk="docker", exist_ok=True)

stage = tempfile.mkdtemp()
shutil.copytree(f"{root}/src", f"{stage}/src", ignore=shutil.ignore_patterns("__pycache__", ".env*", "result", "graph"))
shutil.copytree(f"{root}/refdata", f"{stage}/refdata")
for f in ["requirements.txt", "LICENSE.md"]:
    shutil.copy(f"{root}/{f}", stage)
for f in ["Dockerfile", "README.md"]:
    shutil.copy(f"{root}/local/hf/{f}", stage)
api.upload_folder(folder_path=stage, repo_id=repo, repo_type="space", commit_message="Deploy MyeGPT")

keys = ["OPENAI_API_KEY", "MODEL_ID", "EMBEDDINGS_MODEL_PROVIDER", "EMBEDDINGS_TABLE_SUFFIX",
        "DBHOSTNAME", "DBUSERNAME", "DBPASSWORD", "JWT_SECRET_KEY", "JWT_SECURITY_SALT",
        "API_BYPASS_TOKEN", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_SERVER", "LANGSMITH_TRACING_V2"]
for k in keys:
    api.add_space_secret(repo, k, env[k])
api.add_space_secret(repo, "SERVER_BASE_URL", url)
api.restart_space(repo)
print("secrets set:", len(keys) + 1, "-> restarted")
