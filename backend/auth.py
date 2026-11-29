import os

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext

from database import create_user, get_user_by_email, list_users_for_admin, record_login

router = APIRouter()

pwd_context = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto"
)


class RegisterData(BaseModel):
    full_name: str
    email: EmailStr
    password: str


class LoginData(BaseModel):
    email: EmailStr
    password: str


def user_payload(user):
    return {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"]
    }


@router.post("/register")
def register(data: RegisterData):
    if len(data.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 8 characters"
        )

    email = str(data.email).lower()
    password_hash = pwd_context.hash(data.password)
    success = create_user(data.full_name, email, password_hash)

    if not success:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    user = get_user_by_email(email)

    return {
        "message": "Account created successfully",
        "user": user_payload(user)
    }


@router.post("/login")
def login(data: LoginData):
    user = get_user_by_email(str(data.email).lower())

    if not user or not pwd_context.verify(data.password, user["password_hash"]):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    record_login(user["id"])

    return {
        "message": "Login successful",
        "user": user_payload(user)
    }


@router.get("/admin/users")
def admin_users(x_admin_password: str | None = Header(default=None)):
    expected = os.getenv("ADMIN_PASSWORD", "").strip()

    if not expected or x_admin_password != expected:
        raise HTTPException(
            status_code=401,
            detail="Invalid admin password"
        )

    return {"users": list_users_for_admin()}
