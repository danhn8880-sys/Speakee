from pydantic import BaseModel


class UserRequest(BaseModel):
    fullname: str
    job     : str
    age     : int
    level   : str
    goal    : str

class UserResponse(BaseModel):
    id: int
    fullname: str
    job: str
    age: int
    level: str
    goal: str