# Dependency: firebase-admin>=6.5.0
# Install with: pip install firebase-admin
#
# This module provides Firebase ID token verification for the web dashboard
# authentication flow. WhatsApp users are identified by phone number directly;
# web dashboard users authenticate via Firebase phone/email and exchange the
# Firebase ID token for an EatSync JWT via POST /api/v1/auth/login.

import logging

logger = logging.getLogger(__name__)

_firebase_initialized = False


async def verify_firebase_token(firebase_token: str) -> dict:
    """Verify a Firebase ID token and return normalised decoded claims.

    Returns a dict with keys:
        uid          — Firebase UID (str)
        phone_number — E.164 phone number or empty string
        email        — email address or empty string

    Raises:
        ValueError  — if the token is invalid or expired
        RuntimeError — if Firebase credentials are misconfigured
    """
    global _firebase_initialized

    try:
        import firebase_admin
        from firebase_admin import auth, credentials
    except ImportError as exc:
        raise RuntimeError(
            "firebase-admin is not installed. Add firebase-admin>=6.5.0 to your dependencies."
        ) from exc

    from shared.config import settings

    if not _firebase_initialized and not firebase_admin._apps:
        if not settings.firebase_project_id:
            raise RuntimeError(
                "FIREBASE_PROJECT_ID is not configured. Cannot verify Firebase tokens."
            )
        cred = credentials.Certificate(
            {
                "type": "service_account",
                "project_id": settings.firebase_project_id,
                "private_key": settings.firebase_private_key.replace("\\n", "\n"),
                "client_email": settings.firebase_client_email,
                # Required fields with placeholder values when not provided
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_x509_cert_url": (
                    f"https://www.googleapis.com/robot/v1/metadata/x509/"
                    f"{settings.firebase_client_email.replace('@', '%40')}"
                    if settings.firebase_client_email
                    else ""
                ),
            }
        )
        firebase_admin.initialize_app(cred)
        _firebase_initialized = True
        logger.info("Firebase Admin SDK initialised for project %s", settings.firebase_project_id)

    try:
        decoded = auth.verify_id_token(firebase_token)
    except auth.InvalidIdTokenError as exc:
        raise ValueError(f"Invalid Firebase ID token: {exc}") from exc
    except auth.ExpiredIdTokenError as exc:
        raise ValueError("Firebase ID token has expired") from exc
    except auth.RevokedIdTokenError as exc:
        raise ValueError("Firebase ID token has been revoked") from exc
    except Exception as exc:
        logger.error("Unexpected error verifying Firebase token: %s", exc, exc_info=True)
        raise ValueError(f"Could not verify Firebase token: {exc}") from exc

    return {
        "uid": decoded["uid"],
        "phone_number": decoded.get("phone_number", ""),
        "email": decoded.get("email", ""),
    }
