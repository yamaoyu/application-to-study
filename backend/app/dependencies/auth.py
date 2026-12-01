import os
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.error_codes import NotAuthorizedCode
from app.exceptions import Forbidden, NotAuthorized
from app.models.auth_model import AuthenticatedUser
from app.services.auth.token_verifier import TokenVerifier
from db.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/login",
    auto_error=False,
)


def get_access_token(
    token: Annotated[str | None, Depends(oauth2_scheme)],
) -> str:
    """
    OAuth2PasswordBearerでは{ "Authorization": "Bearer xxx" }の形式でないと
    ライブラリが例外を上げるため、トークンが返ってこない
    その場合でもエラー形式を統一させる役目
    """
    if token is None:
        raise NotAuthorized(
            code=NotAuthorizedCode.NOT_AUTHORIZED,
        )
    return token


def get_token_verifier(db: Annotated[Session, Depends(get_db)]) -> TokenVerifier:
    return TokenVerifier(db)


def get_current_active_user(
    token: Annotated[str, Depends(get_access_token)],
    verifier: Annotated[TokenVerifier, Depends(get_token_verifier)],
) -> AuthenticatedUser:
    user_info = verifier.get_current_user_from_token(token)
    if user_info.status != "active":
        raise Forbidden(code=NotAuthorizedCode.USER_SUSPENDED)
    return user_info


def get_current_user_for_password_change(
    token: Annotated[str, Depends(get_access_token)],
    verifier: Annotated[TokenVerifier, Depends(get_token_verifier)],
) -> AuthenticatedUser:
    return verifier.get_current_user_for_password_change(token)


def get_current_user_for_logout(
    token: Annotated[str, Depends(get_access_token)],
    verifier: Annotated[TokenVerifier, Depends(get_token_verifier)],
) -> AuthenticatedUser:
    return verifier.get_current_user_from_token_for_logout(token)
