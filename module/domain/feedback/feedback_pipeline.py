# module/domain/feedback/feedback_pipeline.py

import asyncio
import tempfile
import os
from typing import Optional
from pydantic import BaseModel
from loguru import logger
import traceback
import subprocess

from module.domain.pronunciation.pronunciation_inference import pronunciation_inference
from module.domain.fluency.fluency_inference import FluencyVAD
from module.domain.agent.grammar_checker import GrammarChecker, GrammarCheckResult
from module.domain.stt.stt_inference import stt_inference
from module.domain.development.development_analyzer import DevelopmentAnalyzer
from module.domain.vocabulary.vocabulary_analyzer import VocabularyAnalyzer
from module.schema.feedback import (
    PronunciationFeedback, 
    FluencyFeedback, 
    AccuracyFeedback,
    DevelopmentFeedback,
    VocabularyFeedback,
    VocabularyDetail
)


class FeedbackResult(BaseModel):
    """Kết quả tổng hợp từ 5 feedbacks"""
    # Individual feedbacks
    pronunciation: PronunciationFeedback
    fluency: FluencyFeedback
    accuracy: AccuracyFeedback
    development: DevelopmentFeedback
    vocabulary: VocabularyFeedback
    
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
        self.development_analyzer = DevelopmentAnalyzer()
        self.vocabulary_analyzer = VocabularyAnalyzer()
        
        # Weights cho overall score (5 categories)
        self.weights = {
            'pronunciation': 0.25,  # 25%
            'fluency': 0.20,        # 20%
            'accuracy': 0.25,       # 25%
            'development': 0.15,    # 15%
            'vocabulary': 0.15      # 15%
        }
    
    async def analyze(
        self,
        user_audio: bytes,
        user_text: Optional[str] = None,
        ai_text: Optional[str] = None,
        conversation_history: Optional[list] = None,
        language: str = "en"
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
                stt_result = await stt_inference(user_audio)
                user_text = stt_result.get('text', '')
                logger.info(f"STT result: {user_text}")
            
            # Step 1: Chạy 5 tác vụ song song
            logger.info("⚡ Running parallel analysis (5 tasks)...")
            
            pronunciation_task = self._analyze_pronunciation(user_audio, user_text, language)
            fluency_task = self._analyze_fluency(user_audio)
            accuracy_task = self._analyze_accuracy(user_text)
            development_task = self._analyze_development(user_text, ai_text, conversation_history)
            vocabulary_task = self._analyze_vocabulary(user_text, conversation_history)
            
            pronunciation_result, fluency_result, accuracy_result, development_result, vocabulary_result = await asyncio.gather(
                pronunciation_task,
                fluency_task,
                accuracy_task,
                development_task,
                vocabulary_task,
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
                logger.error(f"Fluency traceback: {traceback.format_exception(type(fluency_result), fluency_result, fluency_result.__traceback__)}")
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
            
            if isinstance(development_result, Exception):
                logger.error(f"Development analysis failed: {development_result}")
                development_result = {
                    'score': 0.0,
                    'response_relevance': 0.0,
                    'communication_maintenance': 0.0,
                    'idea_development_quality': 0.0,
                    'suggestions': []
                }
            
            if isinstance(vocabulary_result, Exception):
                logger.error(f"Vocabulary analysis failed: {vocabulary_result}")
                vocabulary_result = {
                    'score': 0.0,
                    'range_level': 'extremely_limited',
                    'topic_breadth': 'no_response',
                    'precision_level': 'very_low',
                    'vocabulary_used': [],
                    'assessment': 'Phân tích từ vựng thất bại'
                }
            
            # Step 2: Tính overall score
            overall_score = self._calculate_overall_score(
                pronunciation_result['score'],
                fluency_result['fluency_score'], 
                accuracy_result['score'],
                development_result['score'],
                vocabulary_result['score']  # Already 0-100
            )
            
            # Step 3: Tạo feedback summary
            feedback_summary = self._generate_summary(
                pronunciation_result,
                fluency_result,
                accuracy_result,
                development_result,
                vocabulary_result,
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
            
            development_feedback = DevelopmentFeedback(
                score=development_result['score'],
                response_relevance=development_result['response_relevance'],
                communication_maintenance=development_result['communication_maintenance'],
                idea_development_quality=development_result['idea_development_quality'],
                suggestions=development_result['suggestions']
            )
            
            vocabulary_feedback = VocabularyFeedback(
                score=vocabulary_result['score'],
                range_level=vocabulary_result['range_level'],
                topic_breadth=vocabulary_result['topic_breadth'],
                precision_level=vocabulary_result['precision_level'],
                vocabulary_used=[
                    VocabularyDetail(**v) if isinstance(v, dict) else v 
                    for v in vocabulary_result['vocabulary_used']
                ],
                assessment=vocabulary_result['assessment']
            )
            
            return FeedbackResult(
                pronunciation=pronunciation_feedback,
                fluency=fluency_feedback,
                accuracy=accuracy_feedback,
                development=development_feedback,
                vocabulary=vocabulary_feedback,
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
        logger.debug(f"   Audio size: {len(audio_bytes)} bytes")
        
        # Save audio to temp file (có thể là webm, ogg, hoặc format khác)
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp_input:
            tmp_input.write(audio_bytes)
            input_path = tmp_input.name
            logger.debug(f"   Input audio file: {input_path}")
        
        # Convert to WAV using ffmpeg
        output_path = input_path.replace('.webm', '.wav')
        try:
            # Dùng ffmpeg để convert sang WAV 16kHz mono
            cmd = [
                'ffmpeg', '-y', '-i', input_path,
                '-ar', '16000',  # Sample rate 16kHz
                '-ac', '1',      # Mono
                '-f', 'wav',     # Output format
                output_path
            ]
            logger.debug(f"   Converting audio with ffmpeg: {' '.join(cmd)}")
            
            proc = subprocess.run(cmd, capture_output=True, timeout=30)
            if proc.returncode != 0:
                logger.error(f"   FFmpeg error: {proc.stderr.decode()}")
                raise RuntimeError(f"FFmpeg conversion failed: {proc.stderr.decode()}")
            
            logger.debug(f"   Converted to: {output_path}")
            
            result = self.fluency_vad.compute_fluency(output_path)
            
            # Log kết quả chi tiết
            logger.info("⏱️ Fluency Result:")
            logger.info(f"   📊 Score: {result['fluency_score']:.2f}/100")
            logger.info(f"   ⏸️  Pauses: {result['num_pauses']} lần ngắt")
            logger.info(f"   🔇 Total silence: {result['total_silence_sec']:.2f}s")
            logger.info(f"   📈 Pause ratio: {result['pause_ratio']:.2%}")
            
            # Giải thích lý do nếu điểm thấp
            if result['fluency_score'] < 70:
                logger.warning("⚠️ Fluency thấp! Chi tiết lý do:")
                if result['pause_ratio'] > 0.25:
                    logger.warning(f"   - Pause ratio quá cao ({result['pause_ratio']:.2%}): Bạn ngắt nghỉ nhiều hơn 25% thời gian nói")
                if result['num_pauses'] > 5:
                    logger.warning(f"   - Số lần ngắt nhiều ({result['num_pauses']}): Có nhiều khoảng im lặng giữa các từ/câu")
                if result['total_silence_sec'] > 2:
                    logger.warning(f"   - Tổng thời gian im lặng dài ({result['total_silence_sec']:.2f}s): Nói chưa đủ liên tục")
            
            # Return với fluency_score đã convert sang 0-10
            return {
                'fluency_score': result['fluency_score'],
                'total_silence_sec': result['total_silence_sec'],
                'pause_ratio': result['pause_ratio'],
                'num_pauses': result['num_pauses']
            }
        finally:
            # Cleanup temp files
            if os.path.exists(input_path):
                os.unlink(input_path)
            if os.path.exists(output_path):
                os.unlink(output_path)
    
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
    
    async def _analyze_development(self, user_text: str, ai_text: str = "", conversation_history: list = None) -> dict:
        """Phân tích development (idea development & communication maintenance)"""
        logger.info("🧠 Analyzing development...")
        
        if not user_text or not user_text.strip():
            return {
                'score': 0.0,
                'response_relevance': 0.0,
                'communication_maintenance': 0.0,
                'idea_development_quality': 0.0,
                'suggestions': []
            }
        
        # Analyze với DevelopmentAnalyzer (with conversation context)
        result = await self.development_analyzer.analyze(
            user_text, 
            ai_text,
            conversation_history=conversation_history
        )
        
        return {
            'score': result.score,
            'response_relevance': result.response_relevance,
            'communication_maintenance': result.communication_maintenance,
            'idea_development_quality': result.idea_development_quality,
            'suggestions': result.suggestions
        }
    
    async def _analyze_vocabulary(self, user_text: str, conversation_history: list = None) -> dict:
        """Phân tích vocabulary (range, breadth, precision)"""
        logger.info("📚 Analyzing vocabulary...")
        
        if not user_text or not user_text.strip():
            return {
                'score': 0.0,
                'range_level': 'extremely_limited',
                'topic_breadth': 'no_response',
                'precision_level': 'very_low',
                'vocabulary_used': [],
                'assessment': 'Không có phản hồi'
            }
        
        # Analyze với VocabularyAnalyzer (with conversation context)
        result = await self.vocabulary_analyzer.analyze(
            user_text,
            conversation_history=conversation_history
        )
        
        return {
            'score': result.score,
            'range_level': result.range_level,
            'topic_breadth': result.topic_breadth,
            'precision_level': result.precision_level,
            'vocabulary_used': [v.model_dump() for v in result.vocabulary_used],
            'assessment': result.assessment
        }
    
    def _calculate_overall_score(
        self,
        pronunciation_score: float,
        fluency_score: float,
        accuracy_score: float,
        development_score: float,
        vocabulary_score: float
    ) -> float:
        """Tính điểm tổng hợp có trọng số (5 categories)"""
        overall = (
            pronunciation_score * self.weights['pronunciation'] +
            fluency_score * self.weights['fluency'] +
            accuracy_score * self.weights['accuracy'] +
            development_score * self.weights['development'] +
            vocabulary_score * self.weights['vocabulary']
        )
        return round(overall, 2)
    
    def _generate_summary(
        self,
        pronunciation: dict,
        fluency: dict,
        accuracy: dict,
        development: dict,
        vocabulary: dict,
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
        if fluency['fluency_score'] < 70:
            parts.append(f"\n⏱️ Try to speak more fluently ({fluency['fluency_score']:.1f}/10)")
            parts.append(f"   You had {fluency['num_pauses']} pauses")
        
        # Accuracy
        if accuracy['num_errors'] > 0:
            parts.append(f"\n✏️ Found {accuracy['num_errors']} grammar error(s)")
        
        # Development
        if development['score'] < 60:
            parts.append(f"\n🧠 Development needs improvement ({development['score']:.1f}/100)")
            if development['response_relevance'] < 5:
                parts.append(f"   Try to develop your ideas more fully")
            if development['communication_maintenance'] < 5:
                parts.append(f"   Try to maintain conversation more independently")
            if development['suggestions']:
                parts.append(f"   💡 Tip: {development['suggestions'][0]}")
        
        return "\n".join(parts)


# Example usage
if __name__ == "__main__":
    async def test():
        pipeline = FeedbackPipeline()
        
        # Read test audio
        with open("/home/nguyenhuynh/Documents/english-ai/ai/audio/chatterbox_long/long_pa_1.wav", "rb") as f:
            audio_data = f.read()
        
        # Test Case 1: Low Development (Short isolated response)
        print("\n" + "="*70)
        print("TEST 1: Short isolated response (Expected: Low Development)")
        print("="*70)
        
        conversation_history_1 = [
            {"role": "ai", "content": "What do you like to do in your free time?"},
            {"role": "user", "content": "I like reading."},
            {"role": "ai", "content": "That's nice! What kind of books do you enjoy? Can you tell me more?"}
        ]
        
        result1 = await pipeline.analyze(
            user_audio=audio_data,
            user_text="Yes. Books are good.",
            ai_text="That's nice! What kind of books do you enjoy? Can you tell me more?",
            conversation_history=conversation_history_1,
            language="en"
        )
        
        print(f"\n📊 SCORES BREAKDOWN:")
        print(f"   📢 Pronunciation: {result1.pronunciation.score:.2f}/100")
        print(f"   ⏱️  Fluency: {result1.fluency.score:.2f}/100")
        print(f"   ✏️  Accuracy: {result1.accuracy.score:.2f}/100")
        print(f"   🧠 Development: {result1.development.score:.2f}/100")
        print(f"   📚 Vocabulary: {result1.vocabulary.score:.2f}/100")
        print(f"\n🎯 Overall Score: {result1.overall_score:.2f}/100")
        print(f"   Weights: Pronunciation(25%) + Fluency(20%) + Accuracy(25%) + Development(15%) + Vocabulary(15%)")
        
        print(f"\n🧠 Development Details:")
        print(f"   Response Relevance: {result1.development.response_relevance:.1f}/10")
        print(f"   Communication Maintenance: {result1.development.communication_maintenance:.1f}/10")
        print(f"   Idea Development: {result1.development.idea_development_quality:.1f}/10")
        if result1.development.suggestions:
            print(f"   💡 Suggestions:")
            for s in result1.development.suggestions:
                print(f"      • {s}")
        
        print(f"\n📚 Vocabulary Details:")
        print(f"   Score: {result1.vocabulary.score:.1f}/100")
        print(f"   Range Level: {result1.vocabulary.range_level}")
        print(f"   Topic Breadth: {result1.vocabulary.topic_breadth}")
        print(f"   Precision Level: {result1.vocabulary.precision_level}")
        if result1.vocabulary.vocabulary_used:
            print(f"   📝 Notable Words ({len(result1.vocabulary.vocabulary_used)}):")
            for v in result1.vocabulary.vocabulary_used[:8]:
                print(f"      • {v.word} ({v.level}) - {v.context[:50]}...")
        print(f"   💬 Assessment:")
        print(f"      {result1.vocabulary.assessment}")
    
    asyncio.run(test())