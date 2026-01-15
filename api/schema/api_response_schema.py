from pydantic import BaseModel

class MessageResponse[T](BaseModel):
    status_code: int
    is_successful: bool
    data: T | str | None = None
    metadata: dict | None = None
