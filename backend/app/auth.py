"""登录鉴权依赖：除 /api/health 与 /api/auth/* 外，业务接口统一要求登录。"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str | None = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    if not token:
        raise _unauthorized("未登录或登录已过期")
    try:
        payload = decode_access_token(token)
    except InvalidTokenError as exc:
        raise _unauthorized("未登录或登录已过期") from exc

    username = str(payload.get("sub") or "").strip()
    if not username:
        raise _unauthorized("未登录或登录已过期")
    user = db.execute(select(User).where(User.username == username)).scalars().first()
    if user is None:
        raise _unauthorized("未登录或登录已过期")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="仅运营主管可执行该操作"
        )
    return user
