import uuid
from dataclasses import dataclass

import grpc
from auth_client import AuthClient, AuthError, Role
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

auth_client = AuthClient(settings.auth_target)
bearer = HTTPBearer(auto_error=False)

UNAVAILABLE_CODES = [grpc.StatusCode.UNAVAILABLE, grpc.StatusCode.DEADLINE_EXCEEDED]


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    username: str
    role: Role


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> CurrentUser:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing access token")

    try:
        claims = auth_client.validate_token(credentials.credentials)
    except AuthError as error:
        if error.code in UNAVAILABLE_CODES:
            raise HTTPException(status_code=503, detail="Authentication service unavailable")
        raise HTTPException(status_code=401, detail=error.message)

    return CurrentUser(id=uuid.UUID(claims.sub), username=claims.username, role=claims.role)


def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != Role.ADMINISTRATOR:
        raise HTTPException(status_code=403, detail="Administrator role required")
    return user


def require_maintainer(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != Role.MAINTAINER:
        raise HTTPException(status_code=403, detail="Maintainer role required")
    return user