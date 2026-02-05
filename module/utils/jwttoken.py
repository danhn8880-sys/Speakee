from datetime import datetime, timedelta
from jose import JWTError, jwt
from api.schema.auth_schema import VerifyRequest
from settings import settings


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.SECURITY_ALGORITHM
    )
    return encoded_jwt


def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(
        seconds=settings.REFRESH_TOKEN_EXPIRE_SECONDS
    )
    to_encode.update({"exp": expire, "typ": "refresh"})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.SECURITY_ALGORITHM
    )
    return encoded_jwt


def verify_token(token: str):
    try:
        normalized = (
            token[7:].strip()
            if token and token.lower().startswith("bearer ")
            else token
        )
        payload = jwt.decode(
            normalized, settings.SECRET_KEY, algorithms=[settings.SECURITY_ALGORITHM]
        )
        sub = payload.get("sub")
        if sub is None:
            print("A")
            raise JWTError("Missing subject in token")
        auth_id = int(sub)
        token_data = VerifyRequest(auth_id=auth_id)
        return token_data

    except JWTError as e:
        print(e)
        raise JWTError("Invalid token")
