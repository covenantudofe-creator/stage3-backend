import webbrowser
import httpx
from config import save_token
from urllib.parse import urlparse, parse_qs

API_URL = "http://127.0.0.1:8000"


def login():
    print("🚀 Starting GitHub OAuth login...")

    try:
        # Step 1: open browser login
        auth_url = f"{API_URL}/auth/github/login"
        webbrowser.open(auth_url)

        print("\n📌 After login, you will be redirected to a URL.")
        print("👉 Copy and paste that FULL URL here.\n")

        # Step 2: get callback URL
        callback_url = input("🔗 Callback URL: ").strip()

        if not callback_url:
            print("❌ No URL provided")
            return

        # Step 3: extract code safely
        parsed_url = urlparse(callback_url)
        code = parse_qs(parsed_url.query).get("code")

        if not code:
            print("❌ OAuth code not found in URL")
            return

        code = code[0]

        # Step 4: exchange code for token
        response = httpx.get(
            f"{API_URL}/auth/github/callback",
            params={"code": code},
            timeout=10
        )

        if response.status_code != 200:
            print(f"❌ Server error: {response.text}")
            return

        data = response.json()
        token = data.get("access_token")

        if not token:
            print("❌ Login failed: no token received")
            return

        # Step 5: save token
        save_token(token)

        print("\n✅ Login successful!")
        print("🔐 Token saved locally")

    except Exception as e:
        print(f"❌ Unexpected error: {e}")