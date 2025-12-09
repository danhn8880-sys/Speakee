from pydantic import BaseModel


class FeedbackRequest(BaseModel):
    sentence_id  : int
    pronunciation : str
    fluency : str
    accuracy : str
    lexical : str

class FeedbackResponse(BaseModel):
    id : int
    sentence_id  : int
    pronunciation : str
    fluency : str
    accuracy : str
    lexical : str
