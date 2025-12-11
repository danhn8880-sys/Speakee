"""
Đây là file để xử lý logic session
"""

from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from api.schema.api_response_schema import MessageResponse
from api.schema.session_schema import (ChatHistoryItem, ScenarioInfo,
                                       SessionInitResponse, SessionRequest,
                                       SessionResponse, SessionResumeInfo,
                                       SessionWithDetailsResponse,
                                       UpdateSessionRequest)
from module.database.postgre.repository import (Session, scenario_repository,
                                                sentence_repository,
                                                session_repository,
                                                user_repository)


def init_session(scenario_id: int, auth_id: int) -> SessionInitResponse:
    """
    Initialize session with resume flow per architecture 3.3.2

    Flow:
    1. Check if user has an active session (not ended)
    2. If session exists and last_active < 1 minute ago -> prompt to resume
    3. If session exists but last_active > 1 minute -> create new
    4. If no session exists -> create new
    """
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            raise HTTPException(status_code=404, detail="User not found")

        if not scenario_repository.get_scenario(scenario_id):
            raise HTTPException(status_code=404, detail="Scenario not found")

        # Get last active session
        last_session = session_repository.get_last_active_session(user_id)

        if last_session:
            # Check if resumable (within 1 minute)
            is_resumable = session_repository.is_session_resumable(
                last_session, timeout_minutes=1
            )

            if is_resumable:
                # Prompt user to resume
                resume_info = SessionResumeInfo(
                    session_id=last_session.id,
                    scenario_id=last_session.scenario_id,
                    last_active=last_session.last_active,
                    can_resume=True,
                )
                return SessionInitResponse(
                    status="prompt_resume",
                    session_id=last_session.id,
                    message="Bạn có session trước đó. Bạn muốn tiếp tục không?",
                    resume_info=resume_info,
                )

        # Create new session
        new_session = Session(
            scenario_id=scenario_id,
            user_id=user_id,
            start_time=datetime.now(),
            last_active=datetime.now(),
        )
        result = session_repository.create_session(new_session)

        if result:
            return SessionInitResponse(
                status="new", session_id=result.id, message="Đã tạo session mới"
            )

        raise HTTPException(status_code=400, detail="Failed to create session")

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")


def resume_session(session_id: int, auth_id: int) -> SessionInitResponse:
    """Resume an existing session and return chat history"""
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            raise HTTPException(status_code=404, detail="User not found")

        session = session_repository.get_session(session_id, user_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Update last_active
        session_repository.update_last_active(session_id)

        # Query chat history từ sentences table
        sentences = sentence_repository.get_sentences_by_session(session_id)
        history = []

        if sentences:
            for sentence in sentences:
                # Thêm AI message nếu có
                if sentence.ai_content:
                    history.append(
                        ChatHistoryItem(
                            role="ai",
                            content=sentence.ai_content,
                            audio_url=sentence.ai_audio_url,
                        )
                    )
                # Thêm User message nếu có
                if sentence.user_content:
                    history.append(
                        ChatHistoryItem(
                            role="user",
                            content=sentence.user_content,
                            audio_url=sentence.user_audio_url,
                        )
                    )

        return SessionInitResponse(
            status="resumed",
            session_id=session_id,
            message="Đã tiếp tục session",
            history=history if history else None,
        )

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")


def create_session(data: SessionRequest, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            raise HTTPException(status_code=404, detail="User not found")
        if not scenario_repository.get_scenario(data.scenario_id):
            raise HTTPException(status_code=404, detail="Scenario not found")
        session = Session(
            scenario_id=data.scenario_id,
            user_id=user_id,
            start_time=data.start_time,
            end_time=data.end_time,
        )
        result = session_repository.create_session(session)
        if result:
            response = SessionResponse.model_validate(result.__dict__)
            return MessageResponse(
                status_code=200, is_successful=True, data=response.model_dump()
            )
        raise HTTPException(status_code=400, detail="Failed to create session")
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")


def get_all_sessions(auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )
        sessions_data = session_repository.get_all_sessions(user_id)
        if not sessions_data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any sessions"
            )

        detailed_sessions = []
        for session in sessions_data:
            # Get scenario details
            scenario = scenario_repository.get_scenario(session.scenario_id)
            scenario_info = None
            if scenario:
                scenario_info = ScenarioInfo(
                    id=scenario.id,
                    title=scenario.title,
                    img_url=scenario.img_url,
                    ai_role=scenario.ai_role,
                    user_role=scenario.user_role,
                )

            # Calculate overall score from sentences
            overall_score = None
            sentences = sentence_repository.get_sentences_by_session(session.id)
            if sentences:
                total_fluency = 0
                count_fluency = 0
                total_pronunciation = 0
                count_pronunciation = 0
                total_accuracy = 0
                count_accuracy = 0

                for s in sentences:
                    p_feedback = s.pronunciation_feedback
                    f_feedback = s.fluency_feedback
                    a_feedback = s.accuracy_feedback

                    # Aggregate pronunciation scores
                    if (
                        p_feedback
                        and hasattr(p_feedback, "score")
                        and p_feedback.score is not None
                    ):
                        total_pronunciation += p_feedback.score
                        count_pronunciation += 1
                    elif (
                        p_feedback
                        and isinstance(p_feedback, dict)
                        and "score" in p_feedback
                    ):
                        total_pronunciation += p_feedback["score"]
                        count_pronunciation += 1

                    # Aggregate fluency scores
                    if (
                        f_feedback
                        and hasattr(f_feedback, "score")
                        and f_feedback.score is not None
                    ):
                        total_fluency += f_feedback.score
                        count_fluency += 1
                    elif (
                        f_feedback
                        and isinstance(f_feedback, dict)
                        and "score" in f_feedback
                    ):
                        total_fluency += f_feedback["score"]
                        count_fluency += 1

                    # Aggregate accuracy scores
                    if (
                        a_feedback
                        and hasattr(a_feedback, "score")
                        and a_feedback.score is not None
                    ):
                        total_accuracy += a_feedback.score
                        count_accuracy += 1
                    elif (
                        a_feedback
                        and isinstance(a_feedback, dict)
                        and "score" in a_feedback
                    ):
                        total_accuracy += a_feedback["score"]
                        count_accuracy += 1

                # Calculate averages
                avg_fluency = total_fluency / count_fluency if count_fluency > 0 else 0
                avg_pronunciation = (
                    total_pronunciation / count_pronunciation
                    if count_pronunciation > 0
                    else 0
                )
                avg_accuracy = (
                    total_accuracy / count_accuracy if count_accuracy > 0 else 0
                )

                if avg_fluency or avg_pronunciation or avg_accuracy:
                    overall_score = round(
                        (avg_fluency + avg_pronunciation + avg_accuracy) / 3, 1
                    )

            detailed_session = SessionWithDetailsResponse(
                id=session.id,
                scenario_id=session.scenario_id,
                start_time=session.start_time,
                end_time=session.end_time,
                last_active=session.last_active,
                scenario=scenario_info,
                overall_score=overall_score,
            )
            detailed_sessions.append(detailed_session)

        return MessageResponse(
            status_code=200,
            is_successful=True,
            data=[s.model_dump() for s in detailed_sessions],
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_sessions_by_scenario_id(scenario_id: int, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        data = session_repository.get_session_by_scenario_id(scenario_id, user_id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any sessions"
            )

        if not scenario_repository.get_scenario(data.scenario_id):
            return MessageResponse(
                status_code=404, is_successful=False, data="Scenario not found"
            )

        sessions = [SessionResponse.model_validate(row.__dict__) for row in data]
        return MessageResponse(
            status_code=200, is_successful=True, data=[s.model_dump() for s in sessions]
        )

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_session(id: int, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )
        data = session_repository.get_session(id, user_id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any session"
            )

        session = SessionResponse.model_validate(data.__dict__)
        return MessageResponse(
            status_code=200, is_successful=True, data=session.model_dump()
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def update_session_end_time(id: int, end_time: UpdateSessionRequest, auth_id):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        session = session_repository.get_session(id, user_id)
        if not session:
            return MessageResponse(
                status_code=404, is_successful=False, data="Session not found"
            )

        end_dt = end_time.end_time
        if end_dt.tzinfo is not None:
            end_dt = end_dt.replace(tzinfo=None)
        if end_dt <= session.start_time:
            return MessageResponse(
                status_code=404, is_successful=False, data="Invalid time"
            )

        if session_repository.update_session_end_time(id, end_time):
            return MessageResponse(
                status_code=200, is_successful=True, data="Update successfully"
            )

        return MessageResponse(
            status_code=400, is_successful=False, data="Failed to update session"
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def delete_session(id: int, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )
        data = session_repository.get_session(id, user_id)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any session"
            )
        if session_repository.delete_session(id):
            return MessageResponse(
                status_code=200, is_successful=True, data="Delete successfully"
            )
        return MessageResponse(
            status_code=400, is_successful=False, data="Failed to delete session"
        )

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_session_feedback(id: int, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        session = session_repository.get_session(id, user_id)
        if not session:
            return MessageResponse(
                status_code=404, is_successful=False, data="Session not found"
            )

        sentences = sentence_repository.get_sentences_by_session(id)

        sentence_details = []
        total_fluency = 0
        count_fluency = 0
        total_pronunciation = 0
        count_pronunciation = 0
        total_accuracy = 0
        count_accuracy = 0

        from api.schema.session_schema import (SentenceDetail,
                                               SessionFeedbackResponse)

        for s in sentences:
            # Map feedback to Pydantic models (JSONB dicts form DB)
            p_feedback = s.pronunciation_feedback
            f_feedback = s.fluency_feedback
            a_feedback = s.accuracy_feedback

            # Aggregate scores
            if (
                p_feedback
                and hasattr(p_feedback, "score")
                and p_feedback.score is not None
            ):
                total_pronunciation += p_feedback.score
                count_pronunciation += 1
            elif p_feedback and isinstance(p_feedback, dict) and "score" in p_feedback:
                total_pronunciation += p_feedback["score"]
                count_pronunciation += 1

            if (
                f_feedback
                and hasattr(f_feedback, "score")
                and f_feedback.score is not None
            ):
                total_fluency += f_feedback.score
                count_fluency += 1
            elif f_feedback and isinstance(f_feedback, dict) and "score" in f_feedback:
                total_fluency += f_feedback["score"]
                count_fluency += 1

            if (
                a_feedback
                and hasattr(a_feedback, "score")
                and a_feedback.score is not None
            ):
                total_accuracy += a_feedback.score
                count_accuracy += 1
            elif a_feedback and isinstance(a_feedback, dict) and "score" in a_feedback:
                total_accuracy += a_feedback["score"]
                count_accuracy += 1

            sentence_details.append(
                SentenceDetail(
                    id=s.id,
                    user_content=s.user_content,
                    ai_content=s.ai_content,
                    user_audio_url=s.user_audio_url,
                    ai_audio_url=s.ai_audio_url,
                    pronunciation_feedback=p_feedback,
                    fluency_feedback=f_feedback,
                    accuracy_feedback=a_feedback,
                )
            )

        # Calculate averages
        avg_fluency = total_fluency / count_fluency if count_fluency > 0 else 0
        avg_pronunciation = (
            total_pronunciation / count_pronunciation if count_pronunciation > 0 else 0
        )
        avg_accuracy = total_accuracy / count_accuracy if count_accuracy > 0 else 0
        overall_score = (
            (avg_fluency + avg_pronunciation + avg_accuracy) / 3
            if (avg_fluency or avg_pronunciation or avg_accuracy)
            else 0
        )

        feedback_response = SessionFeedbackResponse(
            session_id=session.id,
            scenario_id=session.scenario_id,
            start_time=session.start_time,
            end_time=session.end_time,
            overall_score=round(overall_score, 1),
            fluency_score=round(avg_fluency, 1),
            pronunciation_score=round(avg_pronunciation, 1),
            accuracy_score=round(avg_accuracy, 1),
            sentences=sentence_details,
        )

        return MessageResponse(
            status_code=200, is_successful=True, data=feedback_response.model_dump()
        )

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
