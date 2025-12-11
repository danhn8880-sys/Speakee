

from api.schema.sentence_schema import SentenceRequest, SentenceResponse
from api.schema.api_response_schema import MessageResponse
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from module.database.postgre import Sentence

def create_sentence(data: SentenceRequest, auth_id: int):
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
        sentence = Sentence(
            session_id=data.session_id,
            audio_url=data.audio_url,
            content=data.content,
            is_of_user=data.is_of_user,
            time_stamp=data.time_stamp,
        )
        result = sentence_repository.create_sentence(sentence)
        if result:
            response = SentenceResponse.model_validate(result.__dict__)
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
    try:
        data = sentence_repository.get_all_sentences()
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any sentences"
            )

        sentences = [SentenceResponse.model_validate(row.__dict__) for row in data]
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
        data = sentence_repository.get_sentences_by_session(session_id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any Sentences"
            )
        sentences = [SentenceResponse.model_validate(row.__dict__) for row in data]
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
    try:
        data = sentence_repository.get_sentence(id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any sentences"
            )

        sentence = SentenceResponse.model_validate(data.__dict__)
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
    try:
        sentence = sentence_repository.get_sentence(id)
        if not sentence:
            return MessageResponse(
                status_code=404, is_successful=False, data="Sentence not found"
            )
        session = session_repository.get_session_by_sentence(sentence.session_id)

        time_stamp = data.time_stamp.replace(tzinfo=None)
        ##check time_stamp nằm trong start_time và end_time của session
        if not (session.start_time <= time_stamp <= session.end_time):
            return MessageResponse(
                status_code=404, is_successful=False, data="Invalid time"
            )

        if sentence_repository.update_sentence(id, data.model_dump()):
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
