"""
Authentication dependencies for FastAPI route protection.
Provides get_current_user (validates JWT) and require_role (checks user role).
— by aaryan
"""

import os
from typing import Tuple

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.models.schema import User
from app.utils.db import get_db

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

# HTTPBearer extracts the token from "Authorization: Bearer <token>" header — by aaryan
_bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Validate JWT from Authorization header and return the authenticated user.
    Use as a FastAPI dependency: Depends(get_current_user)
    — by aaryan
    """
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing subject",
            )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


def require_role(*allowed_roles: str):
    """
    Factory that returns a dependency checking if the user has one of the allowed roles.
    Usage: dependencies=[Depends(require_role("admin", "hr"))]
    — by aaryan
    """

    async def _check_role(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: requires one of {allowed_roles}, got '{current_user.role}'",
            )
        return current_user

    return _check_role
