from fastapi import APIRouter, Depends, status

from app.handlers.auth_handler import get_auth_service, get_current_user
from app.models import UserModel
from app.schemas import ProfileResponse, ProfileUpdateRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/profile", tags=["Profile"])


def _to_profile_response(user: UserModel, profile) -> ProfileResponse:
    return ProfileResponse(
        user_id=user.id,
        name=user.name,
        email=user.email,
        age=user.age,
        role=user.role,
        bio=profile.bio if profile else "",
        city=profile.city if profile else "",
        version=user.version if user.version is not None else 1,
        updated_at=profile.updated_at if profile else None,
    )


@router.get("/me", response_model=ProfileResponse, status_code=status.HTTP_200_OK)
def get_my_profile(
    current_user: UserModel = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> ProfileResponse:
    user, profile = auth_service.get_profile(current_user)
    return _to_profile_response(user, profile)


@router.put("/me", response_model=ProfileResponse, status_code=status.HTTP_200_OK)
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: UserModel = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> ProfileResponse:
    user, profile = auth_service.update_profile(current_user, payload)
    return _to_profile_response(user, profile)
