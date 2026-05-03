from fastapi import HTTPException, Depends
from app.utils.deps import verify_token


def require_role(required_role: str):
    def role_checker(user=Depends(verify_token)):
        user_role = user.get("role")

        if user_role != required_role:
            raise HTTPException(
                status_code=403,
                detail="Forbidden: insufficient permissions"
            )

        return user

    return role_checker