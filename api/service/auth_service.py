from fastapi import HTTPException
from module.utils import jwttoken
from api.schema.auth_schema import RegisterRequest
from module.utils.hashing import crypt_password, verify_password

from sqlalchemy.orm import Session
from module.database.postgre import create_auth, get_auth_with_email, Auth


def login(request):
    is_exist_auth = get_auth_with_email(request.email)
    if not is_exist_auth:
        raise HTTPException(status_code=404, detail="Email not found")

    if not verify_password(request.password, is_exist_auth.hash_pass):
        raise HTTPException(status_code=401, detail="Invalid password")

    access_token = jwttoken.create_access_token(data={"sub": str(is_exist_auth.id)})
    refresh_token = jwttoken.create_refresh_token(data={"sub": str(is_exist_auth.id)})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
    }


def register(data: RegisterRequest):
    is_exist = get_auth_with_email(data.email)
    print(is_exist)
    if is_exist:
        raise HTTPException(status_code=400, detail="Email already registered")

    auth = Auth(
        email=data.email, hash_pass=crypt_password(data.password), provider="email"
    )

    new_auth = create_auth(auth)
    print(new_auth)
    if not new_auth:
        raise Exception(status_code=500, detail="Register error")

    access_token = jwttoken.create_access_token(data={"sub": str(new_auth.id)})
    refresh_token = jwttoken.create_refresh_token(data={"sub": str(new_auth.id)})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
    }


def google_login(google_token: str):
    """
    Handle Google OAuth login.

    Args:
        google_token: Google ID token from frontend

    Returns:
        dict with access_token and refresh_token

    Raises:
        HTTPException: If token is invalid or email conflict exists
    """
    from module.utils.google_oauth import verify_google_token

    # Verify Google token and get user info
    user_info = verify_google_token(google_token)
    google_id = user_info["google_id"]
    email = user_info["email"]

    # Check if user already exists with this email
    existing_auth = get_auth_with_email(email)

    if existing_auth:
        # Check if it's the same Google account
        if existing_auth.provider == "google" and existing_auth.google_id == google_id:
            # Login successful
            pass
        elif existing_auth.provider == "email":
            # Email already registered with password
            raise HTTPException(
                status_code=400,
                detail="Email already registered with password. Please login with email/password.",
            )
        elif (
            existing_auth.provider == "google" and existing_auth.google_id != google_id
        ):
            # Different Google account with same email (unlikely but possible)
            raise HTTPException(
                status_code=400,
                detail="Email already registered with a different Google account.",
            )
    else:
        # Create new Auth record for Google user
        auth = Auth(
            email=email,
            provider="google",
            google_id=google_id,
            hash_pass=None,  # No password for OAuth users
        )
        existing_auth = create_auth(auth)
        if not existing_auth:
            raise HTTPException(status_code=500, detail="Failed to create user account")

    # Generate JWT tokens
    access_token = jwttoken.create_access_token(data={"sub": str(existing_auth.id)})
    refresh_token = jwttoken.create_refresh_token(data={"sub": str(existing_auth.id)})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
    }
