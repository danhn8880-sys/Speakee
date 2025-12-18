"""
Sentence Service - CRUD operations for Sentence records

Note: The main conversation flow uses module/worker/tasks.py to save sentences.
This service provides additional CRUD API endpoints for sentence management.
"""

from typing import List

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from api.schema.api_response_schema import MessageResponse
from api.schema.sentence_schema import SentenceRequest, SentenceResponse
from module.database.postgre import Sentence
from module.database.postgre.repository import (sentence_repository,
                                                session_repository,
                                                user_repository)


def create_sentence(data: SentenceRequest, auth_id: int):
    """Create a new sentence record"""
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )
        if not session_repository.get_session(data.session_id, user_id):
            return MessageResponse(
                status_code=404, is_successful=False, data="Session not found"
            )

        # Convert MessageContent to dict for JSONB storage
        user_content_dict = None
        if data.user_content:
            user_content_dict = data.user_content.model_dump()

        ai_content_list = None
        if data.ai_content:
            ai_content_list = [msg.model_dump() for msg in data.ai_content]

        sentence = Sentence(
            session_id=data.session_id,
            user_content=user_content_dict,
            ai_content=ai_content_list,
        )
        result = sentence_repository.create_sentence(sentence)
        if result:
            response = _sentence_to_response(result)
            return MessageResponse(
                status_code=200, is_successful=True, data=response.model_dump()
            )
        return MessageResponse(
            status_code=400, is_successful=False, data="Failed to create sentence"
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_all_sentences():
    """Get all sentences (admin use)"""
    try:
        data = sentence_repository.get_all_sentences()
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any sentences"
            )

        sentences = [_sentence_to_response(row) for row in data]
        return MessageResponse(
            status_code=200,
            is_successful=True,
            data=[s.model_dump() for s in sentences],
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_sentences_by_session_id(session_id: int, auth_id: int):
    """Get all sentences for a specific session"""
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )
        if not session_repository.get_session(session_id, user_id):
            return MessageResponse(
                status_code=404, is_successful=False, data="Session not found"
            )
        data = sentence_repository.get_sentences_by_session(session_id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any Sentences"
            )
        sentences = [_sentence_to_response(row) for row in data]
        return MessageResponse(
            status_code=200,
            is_successful=True,
            data=[s.model_dump() for s in sentences],
        )

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_sentence(id: int):
    """Get a single sentence by ID"""
    try:
        data = sentence_repository.get_sentence(id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any sentences"
            )

        sentence = _sentence_to_response(data)
        return MessageResponse(
            status_code=200, is_successful=True, data=sentence.model_dump()
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def update_sentence(id: int, data: SentenceRequest):
    """Update a sentence record"""
    try:
        sentence = sentence_repository.get_sentence(id)
        if not sentence:
            return MessageResponse(
                status_code=404, is_successful=False, data="Sentence not found"
            )

        # Build update dict with new schema
        update_data = {}
        if data.user_content:
            update_data["user_content"] = data.user_content.model_dump()
        if data.ai_content:
            update_data["ai_content"] = [msg.model_dump() for msg in data.ai_content]

        if sentence_repository.update_sentence(id, update_data):
            return MessageResponse(
                status_code=200, is_successful=True, data="Update successfully"
            )

        return MessageResponse(
            status_code=400, is_successful=False, data="Failed to update sentence"
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def delete_sentence(id: int):
    """Delete a sentence by ID"""
    try:
        data = sentence_repository.get_sentence(id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any sentences"
            )
        if sentence_repository.delete_sentence(id):
            return MessageResponse(
                status_code=200, is_successful=True, data="Delete successfully"
            )
        return MessageResponse(
            status_code=400, is_successful=False, data="Failed to delete sentence"
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def _sentence_to_response(sentence: Sentence) -> SentenceResponse:
    """Convert a Sentence ORM object to SentenceResponse"""
    return SentenceResponse(
        id=sentence.id,
        session_id=sentence.session_id,
        user_content=sentence.user_content,
        ai_content=sentence.ai_content,
        pronunciation_feedback=sentence.pronunciation_feedback,
        fluency_feedback=sentence.fluency_feedback,
        accuracy_feedback=sentence.accuracy_feedback,
        development_feedback=sentence.development_feedback,
        vocabulary_feedback=sentence.vocabulary_feedback,
        created_at=sentence.created_at,
        updated_at=sentence.updated_at,
    )
