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
    
    auth = Auth(email=data.email, hash_pass=crypt_password(data.password))
    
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
    

