from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies.auth import get_current_user
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def register(payload: RegisterRequest):
    return {"detail": "Registration is scheduled for Day 5"}


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def login(payload: LoginRequest):
    return {"detail": "Login is scheduled for Day 5"}


@router.get("/me", response_model=UserResponse)
async def me(current_user: dict = Depends(get_current_user)):
    raise HTTPException(status_code=501, detail="User lookup is scheduled for Day 5")


@router.post("/logout", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def logout(current_user: dict = Depends(get_current_user)):
    return {"detail": "Logout is scheduled for Day 5"}
