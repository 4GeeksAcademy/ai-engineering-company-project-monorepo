from services.api.auth.security import hash_password
from services.api.auth.password_reset import (
    create_reset_token,
    reset_user_password,
    send_reset_email,
)
import hashlib
import hmac
from resend.exceptions import ResendError
from pydantic import EmailStr, Field
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from services.api.auth import storage
from services.api.auth.models import Profile, Role
from services.api.auth.security import (
    create_access_token,
    get_current_user,
    get_secret_key,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    telemetry_user_id: str


class CurrentUserResponse(BaseModel):
    email: str
    role: Role
    profile: Profile | None


@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends()):
    user = storage.get_user_by_email(form.username)

    if (
        not user
        or not verify_password(form.password, user["hashed_password"])
        or not user["is_active"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(user["id"])
    pseudonym = hmac.new(
        get_secret_key().encode("utf-8"),
        f"brasaland-telemetry:{user['id']}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return {
        "access_token": token,
        "token_type": "bearer",
        "telemetry_user_id": pseudonym,
    }


@router.get("/me", response_model=CurrentUserResponse)
def get_me(current_user=Depends(get_current_user)):
    profile = storage.get_profile_by_user_id(current_user["id"])

    return {
        "email": current_user["email"],
        "role": current_user["role"],
        "profile": profile,
    }


# AUTH-03: Recuperacion y cambio de contrasena


logger = logging.getLogger(__name__)


class MessageResponse(BaseModel):
    message: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(payload: ForgotPasswordRequest):
    user = storage.get_user_by_email(payload.email)

    if user and user["is_active"]:
        token = create_reset_token(user["id"])
        try:
            send_reset_email(user["email"], token)
        except (ResendError, RuntimeError) as error:
            logger.warning(
                "No se pudo entregar el correo de recuperacion (%s)",
                type(error).__name__,
            )

    return {
        "message": (
            "Si esa direccion esta registrada, "
            "recibiras un enlace de recuperacion."
        )
    }


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: ResetPasswordRequest):
    success = reset_user_password(
        payload.token,
        payload.new_password,
    )

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Token invalido, expirado o utilizado",
        )

    return {"message": "Contrasena actualizada correctamente"}


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user=Depends(get_current_user),
):
    if not verify_password(
        payload.current_password,
        current_user["hashed_password"],
    ):
        raise HTTPException(
            status_code=400,
            detail="La contrasena actual es incorrecta",
        )

    storage.update_user(
        current_user["id"],
        {"hashed_password": hash_password(payload.new_password)},
    )

    return {"message": "Contrasena cambiada correctamente"}
