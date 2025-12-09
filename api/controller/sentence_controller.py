from fastapi import APIRouter, Request
from api.schema.sentence_schema import SentenceRequest
from api.schema.api_response_schema import  MessageResponse
from api.service import sentence_service

router = APIRouter(tags=['Sentence'])

@router.post('', response_model=MessageResponse)
def create_sentence(data: SentenceRequest, request: Request):
    return sentence_service.create_sentence(data, request.state.auth_id)

@router.get('', response_model=MessageResponse)
def get_all_sentences():
    return sentence_service.get_all_sentences()


@router.get('/bysession/{session_id}', response_model=MessageResponse)
def get_sentences_by_session(session_id: int, request: Request):
    return sentence_service.get_sentences_by_session_id(session_id, request.state.auth_id)

@router.get('/{sentence_id}', response_model=MessageResponse)
def get_sentence(sentence_id: int):
    return sentence_service.get_sentence(sentence_id)

@router.put('/{sentence_id}', response_model=MessageResponse)
def update_sentence(sentence_id: int, data: SentenceRequest):
    return sentence_service.update_sentence(sentence_id, data)

@router.delete('/{sentence_id}', response_model=MessageResponse)
def delete_sentence(sentence_id: int):
    return sentence_service.delete_sentence(sentence_id)

        