# module/domain/feedback/feedback_pipeline.py

import asyncio
import tempfile
import os
from typing import Optional
from pydantic import BaseModel
from loguru import logger

from module.domain.pronunciation.pronunciation_inference import pronunciation_inference
from module.domain.fluency.fluency_inference import FluencyVAD
from module.domain.agent.grammar_checker import GrammarChecker, GrammarCheckResult
from module.domain.stt.stt_inference import stt_inference
from module.schema.feedback import (
    PronunciationFeedback, 
    FluencyFeedback, 
    AccuracyFeedback
)


class FeedbackResult(BaseModel):
    """Kết quả tổng hợp từ 3 feedbacks"""
    # Individual feedbacks
    pronunciation: PronunciationFeedback
    fluency: FluencyFeedback
    accuracy: AccuracyFeedback
    
    # Overall
    overall_score: float
    feedback_summary: str


class FeedbackPipeline:
    """
    Pipeline tổng hợp để đánh giá:
    - Pronunciation (từ audio)
    - Fluency (từ audio)
    - Accuracy (từ text grammar)
    """
    
    def __init__(self):
        self.fluency_vad = FluencyVAD()
        self.grammar_checker = GrammarChecker()
        
        # Weights cho overall score
        self.weights = {
            'pronunciation': 0.4,  # 40%
            'fluency': 0.3,        # 30%
            'accuracy': 0.3        # 30%
        }
    
    async def analyze(
        self,
        user_audio: bytes,
        user_text: Optional[str] = None,
        language: str = "en"
    ) -> FeedbackResult:
        """
        Phân tích tổng hợp feedback
        
        Args:
            user_audio: Audio bytes của user
            user_text: Text của user (nếu có), nếu không có sẽ dùng STT
            language: Language code
            
        Returns:
            FeedbackResult với đầy đủ thông tin
        """
        try:
            logger.info("🚀 Starting feedback pipeline...")
            
            # Step 0: Nếu không có user_text, dùng STT
            if not user_text:
                logger.info("📝 No user_text provided, using STT...")
                stt_result = await stt_inference(user_audio)
                user_text = stt_result.get('text', '')
                logger.info(f"STT result: {user_text}")
            
            # Step 1: Chạy 3 tác vụ song song
            logger.info("⚡ Running parallel analysis...")
            
            pronunciation_task = self._analyze_pronunciation(user_audio, user_text, language)
            fluency_task = self._analyze_fluency(user_audio)
            accuracy_task = self._analyze_accuracy(user_text)
            
            pronunciation_result, fluency_result, accuracy_result = await asyncio.gather(
                pronunciation_task,
                fluency_task,
                accuracy_task,
                return_exceptions=True
            )
            
            # Handle exceptions
            if isinstance(pronunciation_result, Exception):
                logger.error(f"Pronunciation analysis failed: {pronunciation_result}")
                pronunciation_result = {
                    'score': 0.0,
                    'status': 'error',
                    'message': 'Analysis failed',
                    'errors': {},
                    'audio_urls': {}
                }
            
            if isinstance(fluency_result, Exception):
                logger.error(f"Fluency analysis failed: {fluency_result}")
                fluency_result = {
                    'fluency_score': 0.0,
                    'total_silence_sec': 0.0,
                    'pause_ratio': 0.0,
                    'num_pauses': 0
                }
            
            if isinstance(accuracy_result, Exception):
                logger.error(f"Accuracy analysis failed: {accuracy_result}")
                accuracy_result = {
                    'score': 0.0,
                    'errors': [],
                    'num_errors': 0
                }
            
            # Step 2: Tính overall score
            overall_score = self._calculate_overall_score(
                pronunciation_result['score'],
                fluency_result['fluency_score'] * 10,  # Convert 0-10 to 0-100
                accuracy_result['score']
            )
            
            # Step 3: Tạo feedback summary
            feedback_summary = self._generate_summary(
                pronunciation_result,
                fluency_result,
                accuracy_result,
                overall_score
            )
            
            logger.info(f"✅ Feedback pipeline completed. Overall score: {overall_score:.2f}")
            
            # Tạo các feedback objects
            pronunciation_feedback = PronunciationFeedback(
                score=pronunciation_result['score'],
                status=pronunciation_result['status'],
                message=pronunciation_result['message'],
                errors=pronunciation_result['errors'],
                audio_urls=pronunciation_result.get('audio_urls', {})
            )
            
            fluency_feedback = FluencyFeedback(
                score=fluency_result['fluency_score'],
                total_silence_sec=fluency_result['total_silence_sec'],
                pause_ratio=fluency_result['pause_ratio'],
                num_pauses=fluency_result['num_pauses']
            )
            
            accuracy_feedback = AccuracyFeedback(
                score=accuracy_result['score'],
                grammar_errors=accuracy_result['errors'],
                num_grammar_errors=accuracy_result['num_errors'],
                word_error_rate=0.0  # TODO: Implement WER calculation if needed
            )
            
            return FeedbackResult(
                pronunciation=pronunciation_feedback,
                fluency=fluency_feedback,
                accuracy=accuracy_feedback,
                overall_score=overall_score,
                feedback_summary=feedback_summary
            )
            
        except Exception as e:
            logger.error(f"Feedback pipeline error: {e}", exc_info=True)
            raise
    
    async def _analyze_pronunciation(self, audio_bytes: bytes, transcript: str, language: str) -> dict:
        """Phân tích pronunciation"""
        logger.info("🎤 Analyzing pronunciation...")
        result = await pronunciation_inference(audio_bytes, transcript, language)
        
        return {
            'score': result.overall_score,
            'status': result.status,
            'message': result.message,
            'errors': result.errors,
            'audio_urls': result.audio_urls
        }
    
    async def _analyze_fluency(self, audio_bytes: bytes) -> dict:
        """Phân tích fluency"""
        logger.info("⏱️ Analyzing fluency...")
        
        # Save audio to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name
        
        try:
            result = self.fluency_vad.compute_fluency(tmp_path)
            return result
        finally:
            os.unlink(tmp_path)
    
    async def _analyze_accuracy(self, user_text: str) -> dict:
        """Phân tích accuracy (grammar)"""
        logger.info("📝 Analyzing accuracy (grammar)...")
        
        if not user_text or not user_text.strip():
            return {
                'score': 100.0,
                'errors': [],
                'num_errors': 0
            }
        
        # Check grammar
        grammar_result: GrammarCheckResult = await self.grammar_checker.check_grammar([user_text])
        
        # Calculate score based on errors
        num_errors = len(grammar_result.errors)
        score = max(0, 100 - (num_errors * 15))  # Mỗi lỗi trừ 15 điểm
        
        return {
            'score': score,
            'errors': [err.model_dump() for err in grammar_result.errors],
            'num_errors': num_errors
        }
    
    def _calculate_overall_score(
        self,
        pronunciation_score: float,
        fluency_score: float,
        accuracy_score: float
    ) -> float:
        """Tính điểm tổng hợp có trọng số"""
        overall = (
            pronunciation_score * self.weights['pronunciation'] +
            fluency_score * self.weights['fluency'] +
            accuracy_score * self.weights['accuracy']
        )
        return round(overall, 2)
    
    def _generate_summary(
        self,
        pronunciation: dict,
        fluency: dict,
        accuracy: dict,
        overall: float
    ) -> str:
        """Tạo feedback summary"""
        parts = []
        
        # Overall
        if overall >= 80:
            parts.append(f"🎉 Excellent! Overall score: {overall:.1f}/100")
        elif overall >= 60:
            parts.append(f"👍 Good job! Overall score: {overall:.1f}/100")
        else:
            parts.append(f"💪 Keep practicing! Overall score: {overall:.1f}/100")
        
        # Pronunciation
        if pronunciation['score'] < 70:
            parts.append(f"\n📢 Pronunciation needs improvement ({pronunciation['score']:.1f}/100)")
            if pronunciation['errors']:
                parts.append(f"   Found {len(pronunciation['errors'])} word(s) with pronunciation errors:")
                for word, error in list(pronunciation['errors'].items())[:3]:  # Chỉ hiện 3 lỗi đầu
                    parts.append(f"   • {word}: {error}")
        
        # Fluency
        if fluency['fluency_score'] < 7:
            parts.append(f"\n⏱️ Try to speak more fluently ({fluency['fluency_score']:.1f}/10)")
            parts.append(f"   You had {fluency['num_pauses']} pauses")
        
        # Accuracy
        if accuracy['num_errors'] > 0:
            parts.append(f"\n✏️ Found {accuracy['num_errors']} grammar error(s)")
        
        return "\n".join(parts)


# Example usage
if __name__ == "__main__":
    async def test():
        pipeline = FeedbackPipeline()
        
        # Read test audio
        with open("/home/nguyenhuynh/Documents/english-ai/ai/audio/chatterbox_long/long_pa_1.wav", "rb") as f:
            audio_data = f.read()
        
        result = await pipeline.analyze(
            user_audio=audio_data,
            user_text="You did really well today. I can see that you're trying to improve your pronunciation, and it's definitely paying off. Keep practicing every day, even if it's just for a few minutes. Small progress adds up quickly.",
            language="en"
        )
        
        print("="*60)
        print(f"Overall Score: {result.overall_score:.2f}/100")
        print("="*60)
        print(f"\n📢 Pronunciation: {result.pronunciation.score:.2f}/100")
        print(f"   Status: {result.pronunciation.status}")
        print(f"   Message: {result.pronunciation.message}")
        if result.pronunciation.errors:
            print(f"   Errors:")
            for word, error in result.pronunciation.errors.items():
                print(f"      • {word}: {error}")
        if result.pronunciation.audio_urls:
            print(f"   Audio URLs:")
            for word, url in result.pronunciation.audio_urls.items():
                print(f"      • {word}: {url[:80]}...")
        print(f"\n⏱️  Fluency: {result.fluency.score:.2f}/10")
        print(f"   Pauses: {result.fluency.num_pauses}, Total silence: {result.fluency.total_silence_sec:.2f}s")
        print(f"\n✏️  Accuracy: {result.accuracy.score:.2f}/100")
        print(f"   Grammar errors: {result.accuracy.num_grammar_errors}")
        print(f"\n📝 Summary:\n{result.feedback_summary}")
        print("="*60)
    
    asyncio.run(test())