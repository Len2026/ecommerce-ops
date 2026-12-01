"""登录接口：除 health 外唯一无需 token 的业务入口。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import User
from app.schemas import LoginIn, TokenOut, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name or user.username,
        role=user.role,
    )


@router.post("/login", response_model=TokenOut, summary="登录获取 token")
def login(payload: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = db.execute(
        select(User).where(User.username == payload.username.strip())
    ).scalars().first()
    if user is None or not verify_password(payload.password, user.password_hash):
        # 统一模糊提示，不区分用户名不存在与密码错误
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误"
        )
    return TokenOut(
        access_token=create_access_token(user.username, user.role),
        user=user_out(user),
    )


@router.get("/me", response_model=UserOut, summary="当前登录用户")
def me(user: User = Depends(get_current_user)) -> UserOut:
    return user_out(user)
