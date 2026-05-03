import os
import json

CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".insighta")
CONFIG_FILE = os.path.join(CONFIG_DIR, "credentials.json")


def save_token(token: str):
    os.makedirs(CONFIG_DIR, exist_ok=True)

    with open(CONFIG_FILE, "w") as f:
        json.dump({"access_token": token}, f)


def load_token():
    if not os.path.exists(CONFIG_FILE):
        return None

    with open(CONFIG_FILE, "r") as f:
        return json.load(f).get("access_token")