# module/domain/feedback/feedback.py

import asyncio
import tempfile
import os
from typing import Optional
from loguru import logger
import subprocess

from module.domain.triton_client import triton_client
from module.domain.agent.grammar_checker import GrammarChecker, GrammarCheckResult
from module.domain.feedback.development_analyzer import DevelopmentAnalyzer
from module.domain.feedback.vocabulary_analyzer import VocabularyAnalyzer
from module.domain.feedback.feedback_result import FeedbackResult
from module.schema.feedback import (
    PronunciationFeedback,
    AccuracyFeedback,
    DevelopmentFeedback,
    VocabularyFeedback,
    VocabularyDetail,
)


class Feedback:
    """
    Pipeline tổng hợp để đánh giá:
    - Pronunciation (từ audio)
    - Accuracy (từ text grammar)
    - Development (idea development & communication maintenance)
    - Vocabulary (range, breadth, precision)
    """

    def __init__(self):
        self.grammar_checker = GrammarChecker()
        self.development_analyzer = DevelopmentAnalyzer()
        self.vocabulary_analyzer = VocabularyAnalyzer()

        # Weights cho overall score (4 categories - fluency removed)
        self.weights = {
            "pronunciation": 0.30,  # 30%
            "accuracy": 0.30,  # 30%
            "development": 0.20,  # 20%
            "vocabulary": 0.20,  # 20%
        }

    async def analyze(
        self,
        user_audio: bytes,
        user_text: Optional[str] = None,
        ai_text: Optional[str] = None,
        conversation_history: Optional[list] = None,
        language: str = "en",
    ) -> FeedbackResult:
        """
        Phân tích tổng hợp feedback

        Args:
            user_audio: Audio bytes của user
            user_text: Text của user (nếu có), nếu không có sẽ dùng STT
            ai_text: Text AI trả lời (cho development analysis)
            conversation_history: Lịch sử cuộc hội thoại [{'role': 'user/ai', 'content': '...'}]
            language: Language code

        Returns:
            FeedbackResult với đầy đủ thông tin
        """
        try:
            logger.info("🚀 Starting feedback pipeline...")

            # Step 0: Nếu không có user_text, dùng STT
            if not user_text:
                logger.info("📝 No user_text provided, using STT...")
                stt_result = await triton_client.get_text_from_audio(user_audio)
                user_text = stt_result.get("text", "")
                logger.info(f"STT result: {user_text}")

            # Step 1: Chạy 4 tác vụ song song
            logger.info("⚡ Running parallel analysis (4 tasks)...")

            pronunciation_task = self._analyze_pronunciation(
                user_audio, user_text, language
            )
            accuracy_task = self._analyze_accuracy(user_text)
            development_task = self._analyze_development(
                user_text, ai_text, conversation_history
            )
            vocabulary_task = self._analyze_vocabulary(user_text, conversation_history)

            (
                pronunciation_result,
                accuracy_result,
                development_result,
                vocabulary_result,
            ) = await asyncio.gather(
                pronunciation_task,
                accuracy_task,
                development_task,
                vocabulary_task,
                return_exceptions=True,
            )

            # Handle exceptions
            if isinstance(pronunciation_result, Exception):
                logger.error(f"Pronunciation analysis failed: {pronunciation_result}")
                pronunciation_result = {
                    "score": 0.0,
                    "status": "error",
                    "message": "Analysis failed",
                    "errors": {},
                    "audio_urls": {},
                }


            if isinstance(accuracy_result, Exception):
                logger.error(f"Accuracy analysis failed: {accuracy_result}")
                accuracy_result = {"score": 0.0, "errors": [], "num_errors": 0}

            if isinstance(development_result, Exception):
                logger.error(f"Development analysis failed: {development_result}")
                development_result = {
                    "score": 0.0,
                    "response_relevance": 0.0,
                    "communication_maintenance": 0.0,
                    "idea_development_quality": 0.0,
                    "suggestions": [],
                }

            if isinstance(vocabulary_result, Exception):
                logger.error(f"Vocabulary analysis failed: {vocabulary_result}")
                vocabulary_result = {
                    "score": 0.0,
                    "range_level": "extremely_limited",
                    "topic_breadth": "no_response",
                    "precision_level": "very_low",
                    "vocabulary_used": [],
                    "assessment": "Phân tích từ vựng thất bại",
                }

            # Step 2: Tính overall score (4 categories)
            overall_score = self._calculate_overall_score(
                pronunciation_result["score"],
                accuracy_result["score"],
                development_result["score"],
                vocabulary_result["score"],
            )

            # Step 3: Tạo feedback summary
            feedback_summary = self._generate_summary(
                pronunciation_result,
                accuracy_result,
                development_result,
                vocabulary_result,
                overall_score,
            )

            logger.info(
                f"✅ Feedback pipeline completed. Overall score: {overall_score:.2f}"
            )

            # Tạo các feedback objects
            pronunciation_feedback = PronunciationFeedback(
                score=pronunciation_result["score"],
                status=pronunciation_result["status"],
                message=pronunciation_result["message"],
                errors={
                    (k if isinstance(k, str) else str(k) if k is not None else ""):
                    (v if isinstance(v, str) else str(v) if v is not None else "")
                    for k, v in (pronunciation_result.get("errors") or {}).items()
                },
                audio_urls={
                    (k if isinstance(k, str) else str(k) if k is not None else ""):
                    (v if isinstance(v, str) else str(v) if v is not None else "")
                    for k, v in (pronunciation_result.get("audio_urls") or {}).items()
                },
            )

            accuracy_feedback = AccuracyFeedback(
                score=accuracy_result["score"],
                grammar_errors=accuracy_result["errors"],
                num_grammar_errors=accuracy_result["num_errors"],
                word_error_rate=0.0,  # WER calculation not yet implemented
            )

            development_feedback = DevelopmentFeedback(
                score=development_result["score"],
                response_relevance=development_result["response_relevance"],
                communication_maintenance=development_result[
                    "communication_maintenance"
                ],
                idea_development_quality=development_result["idea_development_quality"],
                suggestions=development_result["suggestions"],
            )

            vocabulary_feedback = VocabularyFeedback(
                score=vocabulary_result["score"],
                range_level=vocabulary_result["range_level"],
                topic_breadth=vocabulary_result["topic_breadth"],
                precision_level=vocabulary_result["precision_level"],
                vocabulary_used=[
                    VocabularyDetail(**v) if isinstance(v, dict) else v
                    for v in vocabulary_result["vocabulary_used"]
                ],
                assessment=vocabulary_result["assessment"],
            )

            return FeedbackResult(
                pronunciation=pronunciation_feedback,
                accuracy=accuracy_feedback,
                development=development_feedback,
                vocabulary=vocabulary_feedback,
                overall_score=overall_score,
                feedback_summary=feedback_summary,
            )

        except Exception as e:
            logger.error(f"Feedback pipeline error: {e}", exc_info=True)
            raise

    async def _analyze_pronunciation(
        self, audio_bytes: bytes, transcript: str, language: str  # noqa: ARG002
    ) -> dict:
        """Phân tích pronunciation"""
        logger.info("🎤 Analyzing pronunciation...")
        # Note: language param is currently unused in the new Triton architecture as models are English-focused
        result = await triton_client.pronunciation_assessment(audio_bytes, transcript)

        return {
            "score": result.overall_score,
            "status": result.status,
            "message": result.message,
            "errors": result.errors,
            "audio_urls": result.audio_urls,
        }

    async def _analyze_accuracy(self, user_text: str) -> dict:
        """Phân tích accuracy (grammar)"""
        logger.info("📝 Analyzing accuracy (grammar)...")

        if not user_text or not user_text.strip():
            return {"score": 10.0, "errors": [], "num_errors": 0}

        # Check grammar
        grammar_result: GrammarCheckResult = await self.grammar_checker.check_grammar(
            [user_text]
        )

        # Calculate score based on errors (0-10 scale)
        num_errors = len(grammar_result.errors)
        score = max(0, 10 - (num_errors * 1.5))  # Mỗi lỗi trừ 1.5 điểm

        return {
            "score": round(score, 2),
            "errors": [err.model_dump() for err in grammar_result.errors],
            "num_errors": num_errors,
        }

    async def _analyze_development(
        self, user_text: str, ai_text: str = "", conversation_history: list = None
    ) -> dict:
        """Phân tích development (idea development & communication maintenance)"""
        logger.info("🧠 Analyzing development...")

        if not user_text or not user_text.strip():
            return {
                "score": 0.0,
                "response_relevance": 0.0,
                "communication_maintenance": 0.0,
                "idea_development_quality": 0.0,
                "suggestions": [],
            }

        # Analyze với DevelopmentAnalyzer (with conversation context)
        result = await self.development_analyzer.analyze(
            user_text, ai_text, conversation_history=conversation_history
        )

        return {
            "score": result.score,
            "response_relevance": result.response_relevance,
            "communication_maintenance": result.communication_maintenance,
            "idea_development_quality": result.idea_development_quality,
            "suggestions": result.suggestions,
        }

    async def _analyze_vocabulary(
        self, user_text: str, conversation_history: list = None
    ) -> dict:
        """Phân tích vocabulary (range, breadth, precision)"""
        logger.info("📚 Analyzing vocabulary...")

        if not user_text or not user_text.strip():
            return {
                "score": 0.0,
                "range_level": "extremely_limited",
                "topic_breadth": "no_response",
                "precision_level": "very_low",
                "vocabulary_used": [],
                "assessment": "Không có phản hồi",
            }

        # Analyze với VocabularyAnalyzer (with conversation context)
        result = await self.vocabulary_analyzer.analyze(
            user_text, conversation_history=conversation_history
        )

        return {
            "score": result.score,
            "range_level": result.range_level,
            "topic_breadth": result.topic_breadth,
            "precision_level": result.precision_level,
            "vocabulary_used": [v.model_dump() for v in result.vocabulary_used],
            "assessment": result.assessment,
        }

    def _calculate_overall_score(
        self,
        pronunciation_score: float,
        accuracy_score: float,
        development_score: float,
        vocabulary_score: float,
    ) -> float:
        """Tính điểm tổng hợp có trọng số (4 categories), tất cả đều ở thang 0-10."""
        # Các score đầu vào đang ở thang 0-10
        overall = (
            pronunciation_score * self.weights["pronunciation"]
            + accuracy_score * self.weights["accuracy"]
            + development_score * self.weights["development"]
            + vocabulary_score * self.weights["vocabulary"]
        )
        return round(overall, 2)

    def _generate_summary(
        self,
        pronunciation: dict,
        accuracy: dict,
        development: dict,
        vocabulary: dict,
        overall: float,
    ) -> str:
        """Tạo feedback summary"""
        parts = []

        # Overall (0-10)
        if overall >= 8:
            parts.append(f"🎉 Excellent! Overall score: {overall:.1f}/10")
        elif overall >= 6:
            parts.append(f"👍 Good job! Overall score: {overall:.1f}/10")
        else:
            parts.append(f"💪 Keep practicing! Overall score: {overall:.1f}/10")

        # Pronunciation
        if pronunciation["score"] < 7.0:
            parts.append(
                f"\n📢 Pronunciation needs improvement ({pronunciation['score']:.1f}/10)"
            )
            if pronunciation["errors"]:
                parts.append(
                    f"   Found {len(pronunciation['errors'])} word(s) with pronunciation errors:"
                )
                for word, error in list(pronunciation["errors"].items())[
                    :3
                ]:  # Chỉ hiện 3 lỗi đầu
                    parts.append(f"   • {word}: {error}")

        # Fluency - removed from evaluation

        # Accuracy
        if accuracy["num_errors"] > 0:
            parts.append(f"\n✏️ Found {accuracy['num_errors']} grammar error(s)")

        # Development
        if development["score"] < 6.0:
            parts.append(
                f"\n🧠 Development needs improvement ({development['score']:.1f}/10)"
            )
            if development["response_relevance"] < 5:
                parts.append("   Try to develop your ideas more fully")
            if development["communication_maintenance"] < 5:
                parts.append("   Try to maintain conversation more independently")
            if development["suggestions"]:
                parts.append(f"   💡 Tip: {development['suggestions'][0]}")

        # Vocabulary
        if vocabulary["score"] < 6.0:
            parts.append(
                f"\n📚 Vocabulary needs improvement ({vocabulary['score']:.1f}/10)"
            )
            parts.append(f"   Range level: {vocabulary['range_level']}")

        return "\n".join(parts)

