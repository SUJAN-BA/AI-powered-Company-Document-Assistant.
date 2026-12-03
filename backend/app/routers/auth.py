from fastapi import APIRouter, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError
from bson import ObjectId

from app.core.database import get_database
from app.dependencies.auth import get_current_user
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.schemas.common import ApiResponse, ERROR_RESPONSES
from app.services.auth_service import login_user, register_user


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    responses=ERROR_RESPONSES,
)
async def register(
    payload: RegisterRequest,
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    user = await register_user(database, payload)
    return {
        "success": True,
        "message": "Your account has been created successfully.",
        "data": user,
    }


@router.post(
    "/login",
    response_model=ApiResponse[TokenResponse],
    responses=ERROR_RESPONSES,
)
async def login(
    payload: LoginRequest,
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    token = await login_user(database, payload)
    return {
        "success": True,
        "message": "Login successful. Welcome back!",
        "data": TokenResponse(access_token=token),
    }


@router.get(
    "/me",
    response_model=ApiResponse[UserResponse],
    responses=ERROR_RESPONSES,
)
async def me(current_user: dict = Depends(get_current_user)):
    return {
        "success": True,
        "message": "Current user retrieved successfully.",
        "data": current_user,
    }


@router.post(
    "/logout",
    response_model=ApiResponse[None],
    responses=ERROR_RESPONSES,
)
async def logout(
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    await database.revoked_tokens.create_index("expires_at", expireAfterSeconds=0)
    try:
        await database.revoked_tokens.insert_one(
            {
                "_id": current_user["token_id"],
                "user_id": ObjectId(current_user["id"]),
                "expires_at": current_user["token_expires_at"],
            }
        )
    except DuplicateKeyError:
        pass
    return {
        "success": True,
        "message": "You have been logged out successfully.",
        "data": None,
    }
