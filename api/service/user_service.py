from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from api.schema.user_schema import UserRequest, UserResponse
from api.schema.api_response_schema import  MessageResponse
from module.database.postgre import user_repository, User

def create_user(data: UserRequest, auth_id: int):
    try:
        if user_repository.get_user_id_by_auth_id(auth_id):
            return MessageResponse(status_code=400, is_successful=False, data="Exist user")

        user = User(
                    auth_id=auth_id,
                    fullname=data.fullname, 
                    age=data.age, 
                    job=data.job, 
                    goal=data.goal,
                    level=data.level)
        result = user_repository.create_user(user)
        if result:
            user_response = UserResponse.model_validate(result.__dict__)
            return MessageResponse(status_code=200, is_successful=True, data=user_response.model_dump())
        return MessageResponse(status_code=400, is_successful=False, data="Failed to create user")
    
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")

def get_all_users():
    try:
        data = user_repository.get_all_users()
        if not data:
            return MessageResponse(status_code=404, is_successful=False, data='Not found any users')
        
        users = [UserResponse.model_validate(row.__dict__) for row in data]
        return MessageResponse(status_code=200, is_successful=True, data=[s.model_dump() for s in users])
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")

def get_user(id: int, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if (not user_id) or (user_id != id):
            return MessageResponse(status_code=404, is_successful=False, data='User not found')
        data = user_repository.get_user(id)
        if not data:
            return MessageResponse(status_code=404, is_successful=False, data='Not found any users')
        
        user = UserResponse.model_validate(data.__dict__)
        return MessageResponse(status_code=200, is_successful=True, data=user.model_dump())

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")

def get_user_by_auth(auth_id: int):
    try:
        data = user_repository.get_user_by_auth_id(auth_id)
        if not data:
            raise HTTPException(status_code=420, detail="Bạn vui lòng cung cấp thông tin tài khoản trước khi đăng nhập")
        user = UserResponse.model_validate(data.__dict__)
        return MessageResponse(status_code=200, is_successful=True, data=user.model_dump())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")

def update_user(id: int, data: UserRequest):
    try:
        if user_repository.update_user(id, data.model_dump()):
            return MessageResponse(status_code=200, is_successful=True, data="Update successfully")
        return MessageResponse(status_code=400, is_successful=False, data="Failed to update user")
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")

def delete_user(id: int):
    try:
        if user_repository.delete_user(id):
            return MessageResponse(status_code=200, is_successful=True, data="Delete successfully")
        return MessageResponse(status_code=400, is_successful=False, data="Failed to delete user")
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
