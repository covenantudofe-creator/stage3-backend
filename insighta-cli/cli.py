import typer
import httpx
from config import load_token
from auth import login

app = typer.Typer()

API_URL = "http://127.0.0.1:8000"


# ----------------------------
# LOGIN COMMAND
# ----------------------------
@app.command("login")
def login_cmd():
    """Login via GitHub OAuth"""
    login()


# ----------------------------
# ME COMMAND
# ----------------------------
@app.command("me")
def me():
    """Get authenticated user info"""
    token = load_token()

    if not token:
        print("❌ Not logged in. Run: python cli.py login")
        return

    try:
        response = httpx.get(
            f"{API_URL}/api/v1/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )

        print(response.json())

    except Exception as e:
        print(f"❌ Request failed: {e}")


# ----------------------------
# DASHBOARD COMMAND
# ----------------------------
@app.command("dashboard")
def dashboard():
    """Fetch user role dashboard"""
    token = load_token()

    if not token:
        print("❌ Not logged in. Run: python cli.py login")
        return

    try:
        response = httpx.get(
            f"{API_URL}/api/v1/analyst/dashboard",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )

        print(response.json())

    except Exception as e:
        print(f"❌ Request failed: {e}")


# ----------------------------
# RUN CLI
# ----------------------------
if __name__ == "__main__":
    app()