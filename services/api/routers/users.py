import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from services.api.dependencies import create_access_token, get_current_user_id
from services.api.middleware.auth import verify_firebase_token
from services.api.middleware.rate_limiter import rate_limit_auth
from shared.db.session import get_db
from shared.db.tables import (
    users_table,
    user_profiles_table,
    user_preferences_table,
)
from shared.models.user import (
    User,
    UserPreferences,
    UserPreferencesUpdate,
    UserProfile,
    UserProfileUpdate,
    UserUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter()


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


@router.post("/auth/login", dependencies=[Depends(rate_limit_auth)])
async def login(
    body: dict,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Exchange a Firebase ID token for an EatSync JWT.

    Request body: {"firebase_token": "<id_token>"}

    The endpoint:
    1. Verifies the Firebase token.
    2. Looks up the user by phone number (or creates one if new).
    3. Returns a signed JWT containing the internal user UUID as ``sub``.
    """
    firebase_token: str = body.get("firebase_token", "")
    if not firebase_token:
        raise HTTPException(status_code=422, detail="firebase_token is required")

    try:
        claims = await verify_firebase_token(firebase_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.error("Firebase configuration error: %s", exc)
        raise HTTPException(status_code=500, detail="Auth service unavailable") from exc

    phone = claims.get("phone_number") or claims.get("email") or claims["uid"]

    row = (
        await db.execute(select(users_table).where(users_table.c.wa_phone_number == phone))
    ).mappings().first()

    if row is None:
        # Auto-create user on first login
        from datetime import datetime, timezone
        from uuid import uuid4

        user_id = uuid4()
        await db.execute(
            users_table.insert().values(
                id=user_id,
                wa_phone_number=phone,
                display_name=claims.get("email", ""),
                email=claims.get("email", ""),
                created_at=datetime.now(tz=timezone.utc),
                updated_at=datetime.now(tz=timezone.utc),
            )
        )
        await db.commit()
        logger.info("Auto-created user %s for phone/uid %s", user_id, phone)
    else:
        user_id = row["id"]

    access_token = create_access_token(str(user_id))
    return {"access_token": access_token, "token_type": "bearer"}


# ---------------------------------------------------------------------------
# User CRUD
# ---------------------------------------------------------------------------


@router.get("/users/me")
async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Return the authenticated user's record."""
    row = (
        await db.execute(
            select(users_table).where(users_table.c.id == UUID(user_id))
        )
    ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="User not found")
    return User(**row)


@router.get("/users/{user_id}")
async def get_user(
    user_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Return a user by UUID. Callers may only fetch their own record unless
    the platform adds admin roles in future."""
    if str(user_id) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    row = (
        await db.execute(select(users_table).where(users_table.c.id == user_id))
    ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="User not found")
    return User(**row)


@router.patch("/users/{user_id}")
async def update_user(
    user_id: UUID,
    payload: UserUpdate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Update display_name and/or email."""
    if str(user_id) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    from datetime import datetime, timezone

    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=422, detail="No fields to update")

    updates["updated_at"] = datetime.now(tz=timezone.utc)
    await db.execute(
        update(users_table).where(users_table.c.id == user_id).values(**updates)
    )
    await db.commit()

    row = (
        await db.execute(select(users_table).where(users_table.c.id == user_id))
    ).mappings().first()
    return User(**row)


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------


@router.get("/users/{user_id}/profile")
async def get_profile(
    user_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    if str(user_id) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    row = (
        await db.execute(
            select(user_profiles_table).where(user_profiles_table.c.user_id == user_id)
        )
    ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return UserProfile(**row)


@router.patch("/users/{user_id}/profile")
async def update_profile(
    user_id: UUID,
    payload: UserProfileUpdate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    if str(user_id) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    from datetime import datetime, timezone

    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=422, detail="No fields to update")

    updates["updated_at"] = datetime.now(tz=timezone.utc)

    # Upsert: update if exists, insert if not
    existing = (
        await db.execute(
            select(user_profiles_table).where(user_profiles_table.c.user_id == user_id)
        )
    ).mappings().first()

    if existing:
        await db.execute(
            update(user_profiles_table)
            .where(user_profiles_table.c.user_id == user_id)
            .values(**updates)
        )
    else:
        from uuid import uuid4

        await db.execute(
            user_profiles_table.insert().values(
                id=uuid4(),
                user_id=user_id,
                updated_at=datetime.now(tz=timezone.utc),
                **{k: v for k, v in updates.items() if k != "updated_at"},
            )
        )

    await db.commit()

    row = (
        await db.execute(
            select(user_profiles_table).where(user_profiles_table.c.user_id == user_id)
        )
    ).mappings().first()
    return UserProfile(**row)


# ---------------------------------------------------------------------------
# Preferences
# ---------------------------------------------------------------------------


@router.get("/users/{user_id}/preferences")
async def get_preferences(
    user_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> UserPreferences:
    if str(user_id) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    row = (
        await db.execute(
            select(user_preferences_table).where(
                user_preferences_table.c.user_id == user_id
            )
        )
    ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="Preferences not found")
    return UserPreferences(**row)


@router.patch("/users/{user_id}/preferences")
async def update_preferences(
    user_id: UUID,
    payload: UserPreferencesUpdate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> UserPreferences:
    if str(user_id) != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    from datetime import datetime, timezone

    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=422, detail="No fields to update")

    updates["updated_at"] = datetime.now(tz=timezone.utc)

    existing = (
        await db.execute(
            select(user_preferences_table).where(
                user_preferences_table.c.user_id == user_id
            )
        )
    ).mappings().first()

    if existing:
        await db.execute(
            update(user_preferences_table)
            .where(user_preferences_table.c.user_id == user_id)
            .values(**updates)
        )
    else:
        from uuid import uuid4

        await db.execute(
            user_preferences_table.insert().values(
                id=uuid4(),
                user_id=user_id,
                updated_at=datetime.now(tz=timezone.utc),
                **{k: v for k, v in updates.items() if k != "updated_at"},
            )
        )

    await db.commit()

    row = (
        await db.execute(
            select(user_preferences_table).where(
                user_preferences_table.c.user_id == user_id
            )
        )
    ).mappings().first()
    return UserPreferences(**row)
