from datetime import datetime, timezone

from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.core.security import create_access_token, hash_password, verify_password
from app.schemas.auth import LoginRequest, RegisterRequest


async def register_user(database, payload: RegisterRequest) -> dict:
    users = database.users
    email = str(payload.email).strip().lower()
    await users.create_index("email", unique=True)

    now = datetime.now(timezone.utc)
    user_document = {
        "name": payload.name.strip(),
        "email": email,
        "password_hash": hash_password(payload.password),
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }

    try:
        result = await users.insert_one(user_document)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        ) from exc

    return {
        "id": str(result.inserted_id),
        "name": user_document["name"],
        "email": email,
        "is_active": True,
    }


async def login_user(database, payload: LoginRequest) -> str:
    email = str(payload.email).strip().lower()
    user = await database.users.find_one({"email": email})
    if user is None or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    return create_access_token(str(user["_id"]))
