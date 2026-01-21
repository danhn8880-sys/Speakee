"""
Vocabulary Analyzer - Đánh giá độ đa dạng và phong phú từ vựng
Phân tích theo rubric: Range, Topic breadth, Precision
"""

import asyncio
from typing import List, Dict
from pydantic import BaseModel
from loguru import logger
from module.domain.agent.agent import Agent
from module.schema.feedback import VocabularyFeedback, VocabularyDetail
from module.domain.feedback.prompts import (
    VOCABULARY_SYSTEM_PROMPT,
    construct_vocabulary_user_prompt
)


class VocabularyAnalysisResult(BaseModel):
    """Kết quả phân tích từ vựng từ LLM"""
    score: float  # 0-10 điểm theo rubric (will be converted to 0-100)
    range_level: str  # "extremely_limited", "limited", "reasonable", "wide", "very_wide"
    topic_breadth: str  # "no_response", "basic_facts", "simple_facts", "diverse_facts", "very_diverse"
    precision_level: str  # "very_low", "low", "moderate", "high", "very_high"
    vocabulary_list: List[Dict[str, str]]  # [{"word": "...", "level": "...", "context": "..."}]
    assessment: str  # Đánh giá chi tiết bằng tiếng Việt


class VocabularyAnalyzer:
    """
    Đánh giá Vocabulary theo rubric Cambridge:
    1. Range of vocabulary (extremely limited → very wide)
    2. Topic breadth (basic facts → diverse ideas with opinions)
    3. Precision in usage (correct → sophisticated)
    """
    
    def __init__(self):
        self.llm_client = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.2,
            max_completion_tokens=2000
        )
    
    async def analyze(
        self, 
        user_text: str,
        context: str = "",
        conversation_history: List[Dict[str, str]] = None
    ) -> VocabularyFeedback:
        """
        Phân tích từ vựng của user theo rubric Cambridge
        
        Args:
            user_text: Text người dùng nói (current turn)
            context: Ngữ cảnh cuộc hội thoại (scenario description)
            conversation_history: Lịch sử 3-5 turns gần nhất [{'role': 'user/ai', 'content': '...'}]
            
        Returns:
            VocabularyFeedback object
        """
        try:
            if not user_text or not user_text.strip():
                return self._get_empty_feedback()
            
            logger.info(f"📚 Analyzing vocabulary for text: {user_text[:100]}...")
            if conversation_history:
                logger.info(f"   With conversation context: {len(conversation_history)} previous turns")
            
            system_prompt = VOCABULARY_SYSTEM_PROMPT
            user_prompt = construct_vocabulary_user_prompt(user_text, context, conversation_history)
            
            # Call LLM với structured output
            result = await self.llm_client.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=VocabularyAnalysisResult
            )
            
            # VALIDATION: Ensure score is 0-10
            if result.score < 0 or result.score > 10:
                logger.warning(f"⚠️  LLM returned invalid score: {result.score}. Clamping to 0-10 range.")
                result.score = max(0, min(10, result.score))
            
            score = round(result.score, 2)  # Keep on 0-10 scale
            
            # Convert vocabulary_list to VocabularyDetail objects
            vocabulary_used = [
                VocabularyDetail(
                    word=v.get("word", ""),
                    level=v.get("level", "basic"),
                    context=v.get("context", "")
                )
                for v in result.vocabulary_list
            ]
            
            logger.info(f"✅ Vocabulary analysis: score={score:.1f}/10, range={result.range_level}")
            
            return VocabularyFeedback(
                score=score,
                range_level=result.range_level,
                topic_breadth=result.topic_breadth,
                precision_level=result.precision_level,
                vocabulary_used=vocabulary_used,
                assessment=result.assessment
            )
            
        except Exception as e:
            logger.error(f"❌ Vocabulary analysis failed: {e}", exc_info=True)
            return self._get_empty_feedback()
    

    
    def _get_empty_feedback(self) -> VocabularyFeedback:
        """Return empty feedback when no valid text"""
        return VocabularyFeedback(
            score=0.0,
            range_level="extremely_limited",
            topic_breadth="no_response",
            precision_level="very_low",
            vocabulary_used=[],
            assessment="Không có phản hồi hoặc phản hồi quá ngắn để đánh giá."
        )
async def _demo():
    analyzer = VocabularyAnalyzer()
    feedback = await analyzer.analyze(
        user_text="I really enjoy reading science fiction books because they expand my imagination.",
        context="Talking about hobbies"
    )
    print(feedback)

if __name__ == "__main__":
    asyncio.run(_demo())