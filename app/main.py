from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse, Response, JSONResponse

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session

import time
import os
from dotenv import load_dotenv
import httpx

# ----------------------------
# INTERNAL IMPORTS
# ----------------------------
from app.utils.auth import create_access_token
from app.utils.deps import verify_token, get_db
from app.utils.rbac import require_role
from app.services.export_service import generate_csv
from app.models import Profile

# ----------------------------
# LOAD ENV
# ----------------------------
load_dotenv()

app = FastAPI(
    title="Insighta Labs+ API",
    description="Secure analytics backend with GitHub OAuth, RBAC, and CLI support",
    version="1.0.0"
)

# ----------------------------
# ENV VARIABLES
# ----------------------------
GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI", "http://127.0.0.1:8000/auth/github/callback")

if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:
    raise Exception("Missing GitHub OAuth credentials in environment variables")


# ----------------------------
# RATE LIMITER
# ----------------------------
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests 🚫"}
    )


# ----------------------------
# LOGGING MIDDLEWARE
# ----------------------------
class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = time.time() - start

        print(f"[LOG] {request.method} {request.url} - {duration:.3f}s")
        return response


app.add_middleware(LoggingMiddleware)


# ----------------------------
# HEALTH CHECK
# ----------------------------
@app.get("/health")
def health():
    return {"status": "ok", "service": "insighta-backend"}


# ----------------------------
# ROOT
# ----------------------------
@app.get("/")
def home():
    return {
        "message": "Insighta Labs+ Backend Running 🚀",
        "version": "1.0.0"
    }


# ----------------------------
# GITHUB LOGIN
# ----------------------------
@limiter.limit("5/minute")
@app.get("/auth/github/login")
def github_login(request: Request):
    github_auth_url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        "&scope=read:user"
    )
    return RedirectResponse(github_auth_url)


# ----------------------------
# GITHUB CALLBACK
# ----------------------------
@app.get("/auth/github/callback")
async def github_callback(code: str):

    if not code:
        raise HTTPException(status_code=400, detail="Missing OAuth code")

    async with httpx.AsyncClient() as client:

        # Exchange code for GitHub token
        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": GITHUB_CLIENT_ID,
                "client_secret": GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": REDIRECT_URI
            },
        )

        token_data = token_response.json()
        github_token = token_data.get("access_token")

        if not github_token:
            raise HTTPException(status_code=400, detail="GitHub authentication failed")

        # Get GitHub user
        user_response = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {github_token}"},
        )

        user = user_response.json()

    # Create internal JWT
    app_token = create_access_token({
        "github_id": user.get("id"),
        "login": user.get("login"),
        "role": "admin" if user.get("site_admin") else "analyst"
    })

    return {
        "message": "Login successful 🚀",
        "access_token": app_token,
        "user": {
            "id": user.get("id"),
            "login": user.get("login"),
            "avatar": user.get("avatar_url"),
        }
    }


# ----------------------------
# AUTH - CURRENT USER
# ----------------------------
@limiter.limit("10/minute")
@app.get("/api/v1/me")
def get_me(request: Request, user=Depends(verify_token)):
    return {"user": user}


# ----------------------------
# ANALYST DASHBOARD
# ----------------------------
@app.get("/api/v1/analyst/dashboard")
def analyst_dashboard(user=Depends(require_role("analyst"))):
    return {
        "message": "Analyst dashboard 📊",
        "user": user
    }


# ----------------------------
# ADMIN DASHBOARD
# ----------------------------
@app.get("/api/v1/admin/dashboard")
def admin_dashboard(user=Depends(require_role("admin"))):
    return {
        "message": "Admin dashboard 🔥",
        "user": user
    }


# ----------------------------
# CSV EXPORT (ADMIN ONLY)
# ----------------------------
@limiter.limit("3/minute")
@app.get("/api/v1/admin/export/csv")
def export_csv(
    request: Request,
    user=Depends(require_role("admin")),
    db: Session = Depends(get_db)
):

    profiles = db.query(Profile).all()

    data = [
        {"id": p.id, "name": p.name, "role": p.role}
        for p in profiles
    ]

    csv_data = generate_csv(data)

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=profiles.csv"
        }
    )