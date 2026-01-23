"""
Đây là file để xử lý logic session
"""

from datetime import datetime, date
from typing import Optional
from fastapi import HTTPException
from loguru import logger
from sqlalchemy.exc import SQLAlchemyError

from api.schema.api_response_schema import MessageResponse
from api.schema.session_schema import (
    ChatHistoryItem,
    ScenarioInfo,
    SentenceDetail,
    SessionFeedbackResponse,
    SessionInitResponse,
    SessionRequest,
    SessionResponse,
    SessionResumeInfo,
    SessionWithDetailsResponse,
    UpdateSessionRequest,
)
from module.database.postgre.repository import (
    Session,
    scenario_repository,
    sentence_repository,
    session_repository,
    user_repository,
)
from module.database.redis_client import redis_client


def init_session(scenario_id: int, auth_id: int) -> SessionInitResponse:
    """
    Initialize session with resume flow per architecture 3.3.2

    Flow:
    1. Check if user has an active session (not ended)
    2. If session exists and end_time < 1 minute ago -> prompt to resume
    3. If session exists but end_time > 1 minute -> create new
    4. If no session exists -> create new
    """
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            raise HTTPException(status_code=404, detail="User not found")

        if not scenario_repository.get_scenario(scenario_id):
            raise HTTPException(status_code=404, detail="Scenario not found")

        # Get recent active session for this specific scenario
        last_session = session_repository.get_recent_active_session(
            user_id, scenario_id
        )
        logger.info(f"🔍 Resume check: user_id={user_id}, last_session={last_session}")

        if last_session:
            logger.info(
                f"🔍 Found session: id={last_session.id}, end_time={last_session.end_time}"
            )
            # Check if resumable (within 5 minutes)
            is_resumable = session_repository.is_session_resumable(
                last_session, timeout_minutes=5
            )
            logger.info(f"🔍 is_resumable={is_resumable}")

            if is_resumable:
                # Prompt user to resume
                resume_info = SessionResumeInfo(
                    session_id=last_session.id,
                    scenario_id=last_session.scenario_id,
                    end_time=last_session.end_time,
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
            end_time=datetime.now(),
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

        # Update end_time (as activity tracker)
        session_repository.update_end_time(session_id)

        # Query chat history từ sentences table
        sentences = sentence_repository.get_sentences_by_session(session_id)
        history = []

        if sentences:
            for sentence in sentences:
                # Thêm AI messages nếu có (ai_content is List[Message])
                if sentence.ai_content:
                    for ai_msg in sentence.ai_content:
                        if isinstance(ai_msg, dict):
                            history.append(
                                ChatHistoryItem(
                                    role="ai",
                                    content=ai_msg.get("content", ""),
                                    audio_url=ai_msg.get("audio_url"),
                                )
                            )
                # Thêm User message nếu có (user_content is Message)
                if sentence.user_content:
                    user_msg = sentence.user_content
                    if isinstance(user_msg, dict):
                        history.append(
                            ChatHistoryItem(
                                role="user",
                                content=user_msg.get("content", ""),
                                audio_url=user_msg.get("audio_url"),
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


def get_all_sessions(
    auth_id: int, offset: int = 1, limit: int = 10, date: Optional[date] = None
):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        # 1. Tính toán skip và lấy data phân trang từ Repository
        skip = (offset - 1) * limit
        sessions_data = session_repository.get_all_sessions(user_id, skip, limit, date)

        if not sessions_data:
            return MessageResponse(
                status_code=200,
                is_successful=True,
                data=[],
                metadata={"has_more": False, "current_page": offset},
            )

        detailed_sessions = []
        for session in sessions_data:
            scenario = scenario_repository.get_scenario(session.scenario_id)
            scenario_info = (
                ScenarioInfo(
                    id=scenario.id,
                    title=scenario.title,
                    img_url=scenario.img_url,
                    ai_role=scenario.ai_role,
                    user_role=scenario.user_role,
                )
                if scenario
                else None
            )

            overall_score = _calculate_session_score(session.id)

            detailed_sessions.append(
                SessionWithDetailsResponse(
                    id=session.id,
                    scenario_id=session.scenario_id,
                    start_time=session.start_time,
                    end_time=session.end_time,
                    scenario=scenario_info,
                    overall_score=overall_score,
                )
            )

        has_more = len(detailed_sessions) == limit

        return MessageResponse(
            status_code=200,
            is_successful=True,
            data=[s.model_dump() for s in detailed_sessions],
            metadata={"has_more": has_more, "current_page": offset},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def _calculate_session_score(session_id: int) -> float:
    sentences = sentence_repository.get_sentences_by_session(session_id)
    if not sentences:
        return 0.0

    scores = {"p": [], "a": [], "d": [], "v": []}
    for s in sentences:
        for key, feedback in [
            ("p", s.pronunciation_feedback),
            ("a", s.accuracy_feedback),
            ("d", s.development_feedback),
            ("v", s.vocabulary_feedback),
        ]:
            score = None
            if feedback:
                if hasattr(feedback, "score") and feedback.score is not None:
                    score = feedback.score
                elif isinstance(feedback, dict) and "score" in feedback:
                    score = feedback["score"]
            if score is not None:
                scores[key].append(score)

    def avg(lst):
        return sum(lst) / len(lst) if lst else 0

    # Return scores in 0-10 scale (no conversion)
    # Average of 4 components: 25% each
    return round(
        avg(scores["p"]) * 0.25
        + avg(scores["a"]) * 0.25
        + avg(scores["d"]) * 0.25
        + avg(scores["v"]) * 0.25,
        1,
    )


def get_sessions_by_scenario_id(
    scenario_id: int, auth_id: int, offset: int = 1, limit: int = 10
):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = session_repository.get_sessions_by_scenario_id(
            scenario_id, user_id, skip, limit
        )

        if not data:
            return MessageResponse(
                status_code=200,
                is_successful=True,
                data={"items": [], "has_more": False},
            )

        sessions = [SessionResponse.model_validate(row.__dict__) for row in data]
        has_more = len(sessions) == limit

        return MessageResponse(
            status_code=200,
            is_successful=True,
            data=[s.model_dump() for s in sessions],
            metadata={"has_more": has_more, "current_page": offset},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_sessions_by_scenario_type(
    type_id: int, auth_id: int, offset: int = 1, limit: int = 10
):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = session_repository.get_sessions_by_scenario_type_id(
            type_id, user_id, skip, limit
        )

        if not data:
            return MessageResponse(
                status_code=200, is_successful=False, data="Not found any sessions"
            )

        sessions = [SessionResponse.model_validate(row.__dict__) for row in data]
        has_more = len(sessions) == limit

        return MessageResponse(
            status_code=200,
            is_successful=True,
            data=[s.model_dump() for s in sessions],
            metadata={"has_more": has_more, "current_page": offset},
        )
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


def get_fluency_comment(score: int) -> str:
    """Return fluency comment based on score (1-10)."""
    score = score // 10
    comments = {
        0: "Bạn không có câu trả lời.",
        1: "Bạn nói rất ngập ngừng và gần như không giữ được mạch câu. Cần luyện các mẫu câu cơ bản hơn.",
        2: "Bạn nói chậm và dừng nhiều lần để nghĩ từ, khiến ý chưa liền mạch.",
        3: "Bạn diễn đạt được ý nhưng vẫn ngập ngừng khá nhiều, tốc độ còn chậm.",
        4: "Bạn nói được ý cơ bản nhưng câu còn rời rạc và thiếu tự nhiên.",
        5: "Bạn nói ổn nhưng vẫn có vài chỗ dừng lại, mạch nói chưa thật sự mượt.",
        6: "Bạn nói khá trôi chảy, chỉ đôi lúc chậm nhịp khi gặp từ khó.",
        7: "Bạn nói tự nhiên, tốc độ đều, chỉ hơi ngập ngừng khi chuyển ý phức tạp.",
        8: "Bạn giữ mạch nói tốt, trôi chảy và chuyển ý mượt mà.",
        9: "Bạn nói rất trôi chảy, hầu như không có độ trễ khi diễn đạt.",
        10: "Bạn nói cực kỳ tự nhiên, mượt và liền mạch từ đầu đến cuối.",
    }
    # Clamp score to 0-10 range
    clamped_score = max(0, min(10, score))
    return comments.get(clamped_score, comments[5])


def get_pronunciation_comment(score: int) -> str:
    """Return pronunciation comment based on score (1-10)."""
    comments = {
        0: "Bạn không có câu trả lời.",
        1: "Bạn phát âm khó nghe và gây gián đoạn giao tiếp.",
        2: "Bạn phát âm nhiều lỗi, người nghe khó hiểu.",
        3: "Bạn phát âm còn yếu, cần rất nhiều nỗ lực để hiểu.",
        4: "Bạn phát âm chưa rõ, đôi lúc gây nhầm lẫn.",
        5: "Bạn phát âm tương đối, nhưng còn nhiều lỗi nhỏ.",
        6: "Bạn phát âm khá rõ, thỉnh thoảng vẫn phải đoán ý.",
        7: "Bạn phát âm dễ hiểu, lỗi không ảnh hưởng nhiều.",
        8: "Bạn phát âm rõ và có sử dụng ngữ điệu.",
        9: "Bạn phát âm rất rõ, ngữ điệu tốt.",
        10: "Bạn phát âm tự nhiên, rõ ràng và truyền đạt ý rất hiệu quả.",
    }
    # Clamp score to 0-10 range
    clamped_score = max(0, min(10, score))
    return comments.get(clamped_score, comments[5])


def get_accuracy_comment(score: int) -> str:
    """Return grammar/accuracy comment based on score (1-10)."""
    comments = {
        0: "Bạn không có câu trả lời.",
        1: "Bạn chỉ dùng được từ/cụm từ rất ngắn, câu chưa hình thành rõ.",
        2: "Bạn dùng câu rất đơn giản và còn sai nhiều.",
        3: "Bạn dùng được vài cấu trúc đơn nhưng lỗi khá thường xuyên.",
        4: "Bạn dùng được câu đơn, nhưng lỗi khiến ý đôi lúc chưa rõ.",
        5: "Bạn dùng được câu đơn khá ổn, ít dùng câu phức.",
        6: "Bạn dùng được nhiều câu đơn, câu phức còn hạn chế nhưng hiểu được.",
        7: "Bạn dùng được cả câu đơn và một số câu phức, lỗi không nhiều.",
        8: "Bạn dùng cấu trúc khá đa dạng, lỗi chủ yếu ở câu phức.",
        9: "Bạn dùng tốt cả câu đơn và câu phức, rất ít lỗi.",
        10: "Bạn dùng cấu trúc linh hoạt, chính xác và rất rõ nghĩa.",
    }
    # Clamp score to 0-10 range
    clamped_score = max(0, min(10, score))
    return comments.get(clamped_score, comments[5])


def get_development_comment(score: int) -> str:
    """Return development comment based on score (1-10)."""
    comments = {
        0: "Bạn không có câu trả lời.",
        1: "Bạn chỉ trả lời rất ngắn gọn, chưa phát triển ý tưởng.",
        2: "Bạn trả lời ngắn và cần rất nhiều gợi ý để duy trì hội thoại.",
        3: "Bạn trả lời đơn giản, thỉnh thoảng phát triển ý nhưng còn hạn chế.",
        4: "Bạn có cố gắng phát triển ý nhưng còn cần nhiều hỗ trợ.",
        5: "Bạn phát triển được một số ý tưởng nhưng còn thiếu chi tiết.",
        6: "Bạn phát triển ý khá tốt, đôi lúc cần gợi ý để mở rộng.",
        7: "Bạn phát triển ý tốt với ví dụ và lý do rõ ràng.",
        8: "Bạn phát triển ý tự nhiên, có chiều sâu và ít cần hỗ trợ.",
        9: "Bạn phát triển ý xuất sắc với nhiều chi tiết và ví dụ cụ thể.",
        10: "Bạn phát triển ý rất tự nhiên, sâu sắc và duy trì hội thoại tốt.",
    }
    # Clamp score to 0-10 range
    clamped_score = max(0, min(10, score))
    return comments.get(clamped_score, comments[5])


def get_vocabulary_comment(score: int) -> str:
    """Return vocabulary comment based on score (1-10)."""
    comments = {
        0: "Bạn không có câu trả lời.",
        1: "Bạn chỉ sử dụng từ vựng rất hạn chế và lặp lại, gặp khó khăn ngay cả với chủ đề cơ bản.",
        2: "Bạn sử dụng từ vựng cực kỳ hạn chế và lặp lại nhiều, chỉ nói được những điều rất đơn giản.",
        3: "Bạn chỉ có thể nói về những sự việc cơ bản với vốn từ hạn chế.",
        4: "Bạn sử dụng vốn từ hạn chế, chủ yếu là từ cơ bản và đôi khi lặp lại.",
        5: "Bạn có thể nói về những sự việc đơn giản với một lượng từ vựng nhất định.",
        6: "Bạn sử dụng hầu hết từ vựng đúng và có thể bày tỏ ý kiến về chủ đề đơn giản.",
        7: "Bạn sử dụng từ vựng đúng với phạm vi hợp lý, có thể thảo luận nhiều chủ đề khác nhau.",
        8: "Bạn sử dụng vốn từ phong phú và chính xác trong nhiều ngữ cảnh khác nhau.",
        9: "Bạn sử dụng vốn từ rộng và có thể dùng từ với độ chính xác cao trong nhiều chủ đề.",
        10: "Bạn sử dụng vốn từ rất phong phú, đa dạng và có thể diễn đạt tinh tế với độ chính xác cao.",
    }
    # Clamp score to 0-10 range
    clamped_score = max(0, min(10, score))
    return comments.get(clamped_score, comments[5])


async def get_session_feedback(id: int, auth_id: int):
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

        # Quick check for pending feedback tasks in Redis
        # Only wait if there are actual pending tasks

        feedback_status = "completed"  # Default to completed
        logger.info(f"Checking for pending feedback tasks for session {id}...")
        try:
            # Quick check first
            pending = await redis_client.get_pending_messages_for_session(id)
            if pending:
                logger.info(
                    f"Found {len(pending)} pending task(s), waiting for completion..."
                )
                all_completed = await redis_client.wait_for_pending_tasks(
                    id, timeout=10, poll_interval=1.0
                )
                if not all_completed:
                    logger.warning(
                        f"Some feedback tasks for session {id} did not complete within timeout. "
                        "Returning partial feedback with pending status."
                    )
                    feedback_status = "pending"
                else:
                    # Reload sentences after tasks completed
                    sentences = sentence_repository.get_sentences_by_session(id)
            else:
                logger.info(
                    f"No pending tasks for session {id}, proceeding immediately."
                )
        except Exception as e:
            logger.warning(
                f"Failed to check pending tasks: {e}. Proceeding with available data."
            )

        sentence_details = []
        total_fluency = 0
        count_fluency = 0
        total_pronunciation = 0
        count_pronunciation = 0
        total_accuracy = 0
        count_accuracy = 0
        total_development = 0
        count_development = 0
        total_vocabulary = 0
        count_vocabulary = 0

        for s in sentences:
            # Map feedback to Pydantic models (JSONB dicts form DB)
            p_feedback = s.pronunciation_feedback
            f_feedback = s.fluency_feedback
            a_feedback = s.accuracy_feedback
            d_feedback = s.development_feedback
            v_feedback = s.vocabulary_feedback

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

            if (
                d_feedback
                and hasattr(d_feedback, "score")
                and d_feedback.score is not None
            ):
                total_development += d_feedback.score
                count_development += 1
            elif d_feedback and isinstance(d_feedback, dict) and "score" in d_feedback:
                total_development += d_feedback["score"]
                count_development += 1

            # Aggregate vocabulary scores (already 0-100)
            if (
                v_feedback
                and hasattr(v_feedback, "score")
                and v_feedback.score is not None
            ):
                total_vocabulary += v_feedback.score
                count_vocabulary += 1
            elif v_feedback and isinstance(v_feedback, dict) and "score" in v_feedback:
                total_vocabulary += v_feedback["score"]
                count_vocabulary += 1

            sentence_details.append(
                SentenceDetail(
                    id=s.id,
                    user_content=s.user_content,  # Now a dict: {content, audio_url}
                    ai_content=s.ai_content,  # Now a List[dict]
                    pronunciation_feedback=p_feedback,
                    fluency_feedback=f_feedback,
                    accuracy_feedback=a_feedback,
                    development_feedback=d_feedback,
                    vocabulary_feedback=v_feedback,
                )
            )

        # Calculate averages (backend returns 0-10 scale)
        avg_fluency = 0  # Fluency not evaluated anymore
        avg_pronunciation = (
            total_pronunciation / count_pronunciation if count_pronunciation > 0 else 0
        )
        avg_accuracy = total_accuracy / count_accuracy if count_accuracy > 0 else 0
        avg_development = (
            total_development / count_development if count_development > 0 else 0
        )
        avg_vocabulary = (
            total_vocabulary / count_vocabulary if count_vocabulary > 0 else 0
        )

        # Keep scores in 0-10 scale (no conversion)
        # Calculate overall score as average of 4 components (no fluency)
        # Each component: 25%
        overall_score = (
            avg_pronunciation * 0.25
            + avg_accuracy * 0.25
            + avg_development * 0.25
            + avg_vocabulary * 0.25
        )

        # Round scores for comments (use 0-10 scale for lookup)
        rounded_fluency = 0  # Not evaluated
        rounded_pronunciation = max(1, min(10, round(avg_pronunciation)))
        rounded_accuracy = max(1, min(10, round(avg_accuracy)))
        rounded_development = max(1, min(10, round(avg_development)))
        rounded_vocabulary = max(1, min(10, round(avg_vocabulary)))

        # Log for debugging
        logger.info(
            f"Session {id} feedback scores - "
            f"pronunciation: {avg_pronunciation:.2f} (rounded: {rounded_pronunciation}), "
            f"accuracy: {avg_accuracy:.2f} (rounded: {rounded_accuracy}), "
            f"development: {avg_development:.2f} (rounded: {rounded_development}), "
            f"vocabulary: {avg_vocabulary:.2f} (rounded: {rounded_vocabulary})"
        )

        feedback_response = SessionFeedbackResponse(
            fluency_comment=get_fluency_comment(rounded_fluency),
            pronunciation_comment=get_pronunciation_comment(rounded_pronunciation),
            accuracy_comment=get_accuracy_comment(rounded_accuracy),
            development_comment=get_development_comment(rounded_development),
            vocabulary_comment=get_vocabulary_comment(rounded_vocabulary),
            session_id=session.id,
            scenario_id=session.scenario_id,
            start_time=session.start_time,
            end_time=session.end_time,
            overall_score=round(overall_score, 1),
            fluency_score=0,  # Not evaluated
            pronunciation_score=round(avg_pronunciation, 1),
            accuracy_score=round(avg_accuracy, 1),
            development_score=round(avg_development, 1),
            vocabulary_score=round(avg_vocabulary, 1),
            sentences=sentence_details,
            feedback_status=feedback_status,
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
