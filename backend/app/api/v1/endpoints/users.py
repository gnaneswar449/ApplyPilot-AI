from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, CurrentUser
from app.models.profile import CareerProfile, CareerPreference
from app.schemas.user import UserOut, UserUpdate
from app.schemas.profile import (
    CareerProfileOut,
    CareerProfileUpdate,
    CareerPreferenceOut,
    CareerPreferenceUpdate,
)

router = APIRouter()


@router.get("/me", response_model=UserOut)
async def read_user_me(current_user: CurrentUser):
    return current_user


@router.patch("/me", response_model=UserOut)
async def update_user_me(
    user_in: UserUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    if user_in.full_name is not None:
        current_user.full_name = user_in.full_name
    if user_in.is_active is not None:
        current_user.is_active = user_in.is_active
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_me(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    current_user.is_active = False
    current_user.deleted_at = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    await db.commit()
    return None


# ---------- Career Profile ----------


@router.get("/profile", response_model=CareerProfileOut)
async def read_career_profile(current_user: CurrentUser):
    if not current_user.profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career profile not found")
    return current_user.profile


@router.put("/profile", response_model=CareerProfileOut)
async def upsert_career_profile(
    profile_in: CareerProfileUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    if not current_user.profile:
        profile = CareerProfile(user_id=current_user.id, **profile_in.model_dump(exclude_unset=True))
        db.add(profile)
    else:
        for field, value in profile_in.model_dump(exclude_unset=True).items():
            setattr(current_user.profile, field, value)
        profile = current_user.profile
    await db.commit()
    await db.refresh(profile)
    return profile


# ---------- Career Preferences ----------


@router.get("/preferences", response_model=CareerPreferenceOut)
async def read_career_preferences(current_user: CurrentUser):
    if not current_user.preferences:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career preferences not found")
    return current_user.preferences


@router.put("/preferences", response_model=CareerPreferenceOut)
async def upsert_career_preferences(
    prefs_in: CareerPreferenceUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    if not current_user.preferences:
        prefs = CareerPreference(user_id=current_user.id, **prefs_in.model_dump(exclude_unset=True))
        db.add(prefs)
    else:
        for field, value in prefs_in.model_dump(exclude_unset=True).items():
            setattr(current_user.preferences, field, value)
        prefs = current_user.preferences
    await db.commit()
    await db.refresh(prefs)
    return prefs
