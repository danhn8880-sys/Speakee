"""
Google OAuth utility functions for verifying and handling Google authentication tokens.
"""

from google.auth.transport import requests
from google.oauth2 import id_token
from fastapi import HTTPException
from settings import settings


def verify_google_token(token: str) -> dict:
    """
    Verify Google ID token and return user information.

    Args:
        token: Google ID token from frontend

    Returns:
        dict with user info containing:
            - sub: Google user ID
            - email: User email
            - name: User full name
            - picture: Profile picture URL

    Raises:
        HTTPException: If token is invalid
    """
    try:
        # Verify the token
        idinfo = id_token.verify_oauth2_token(
            token, requests.Request(), settings.GOOGLE_CLIENT_ID
        )

        # Verify issuer
        if idinfo["iss"] not in ["accounts.google.com", "https://accounts.google.com"]:
            raise ValueError("Wrong issuer.")

        return {
            "google_id": idinfo["sub"],
            "email": idinfo.get("email"),
            "name": idinfo.get("name"),
            "picture": idinfo.get("picture"),
        }
    except ValueError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Google token: {str(e)}")
    except Exception as e:
        raise HTTPException(
            status_code=401, detail=f"Failed to verify Google token: {str(e)}"
        )
