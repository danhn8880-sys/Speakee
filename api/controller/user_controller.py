from fastapi import APIRouter, HTTPException, Request, status, Depends
from api.service import user_service
from api.schema.user_schema import UserRequest, UserResponse
from api.schema.api_response_schema import MessageResponse

router = APIRouter(tags=['User'])

@router.post('', response_model=MessageResponse[UserResponse])
def create_user(data: UserRequest, request: Request):

    return user_service.create_user(data, request.state.auth_id)
    

@router.get('/get_me', response_model=MessageResponse[UserResponse])
def get_user_by_token(request: Request):
    try:
        print(request.state.auth_id)
        return user_service.get_user_by_auth(request.state.auth_id)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@router.get('/', response_model=MessageResponse)
def get_all_users():
    try:
        return user_service.get_all_users()
    except HTTPException as e:
        print(e)
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@router.get('/{id}')
def get_user(id: int, request: Request):
    try:
        return user_service.get_user(id, request.state.auth_id)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@router.put('/{id}', response_model=MessageResponse)
def update_user(id: int, data: UserRequest):
    try:
        return user_service.update_user(id, data)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@router.delete('/{id}', response_model=MessageResponse)
def delete_user(id: int):
    try:
        return user_service.delete_user(id)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
        