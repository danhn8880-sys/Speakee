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
            
            system_prompt = self._get_system_prompt()
            user_prompt = self._get_user_prompt(user_text, context, conversation_history)
            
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
    
    def _get_system_prompt(self) -> str:
        return """You are an expert English VOCABULARY evaluator following Cambridge rubric.

**IMPORTANT: Your score MUST be on a 0-10 scale. Provide a single number from 0 to 10.**

**Focus ONLY on VOCABULARY assessment. Do NOT evaluate grammar, spelling, or sentence structure.**

Evaluate vocabulary based on THREE core criteria: Range, Topic Breadth, and Precision.

**VOCABULARY SCORING RUBRIC (0-10 scale)**

**Score: 9-10 (Excellent - Very Wide Range)**
- Topic breadth: Can discuss a WIDE RANGE of topics with varied vocabulary
- Vocabulary range: VERY WIDE variety - sophisticated, varied expressions, rich word choices
- Word choice precision: Uses words with HIGH PRECISION, nuance, and appropriate context
- range_level: "very_wide"
- topic_breadth: "very_diverse"
- precision_level: "very_high"

**Score: 7-8 (Good - Wide Range)**
- Topic breadth: Can discuss diverse topics with good vocabulary
- Vocabulary range: WIDE variety - good range of different words and expressions
- Word choice precision: Selects appropriate and suitable words for context
- range_level: "wide"
- topic_breadth: "diverse_facts"
- precision_level: "high"

**Score: 5-6 (Satisfactory - Reasonable Range)**
- Topic breadth: Can discuss simple topics with adequate vocabulary
- Vocabulary range: REASONABLE variety - adequate but mostly basic words
- Word choice precision: Generally appropriate word choices with some repetition
- range_level: "reasonable"
- topic_breadth: "simple_facts"
- precision_level: "moderate"

**Score: 3-4 (Limited Range)**
- Topic breadth: Can only discuss very basic topics with limited vocabulary
- Vocabulary range: LIMITED variety - repetitive, relies heavily on basic words
- Word choice precision: Word choices are often too simple or repetitive
- range_level: "limited"
- topic_breadth: "basic_facts"
- precision_level: "low"

**Score: 1-2 (Very Limited - Extremely Limited Range)**
- Topic breadth: Struggles with even basic topics due to vocabulary limitations
- Vocabulary range: EXTREMELY LIMITED - very few different words, heavy repetition
- Word choice precision: Very basic or inappropriate word choices
- range_level: "extremely_limited"
- topic_breadth: "basic_facts" or "no_response"
- precision_level: "very_low"

**Score: 0 (No Response)**
- No answer provided or completely incomprehensible
- range_level: "extremely_limited"
- topic_breadth: "no_response"
- precision_level: "very_low"

**VOCABULARY LIST:**
Identify notable vocabulary items used:
- word: The actual word/phrase used
- level: "basic", "intermediate", or "advanced"
- context: The sentence/phrase containing the word

**ASSESSMENT (in Vietnamese):**
Provide a detailed assessment in Vietnamese explaining:
- Đa dạng và phong phú của từ vựng được sử dụng
- Sự phù hợp của các từ vựng trong ngữ cảnh
- Các từ vựng nổi bật (đơn giản hay nâng cao)
- Gợi ý để mở rộng vốn từ vựng

**REMINDER: 
- Your score field MUST be between 0 and 10 (e.g., 1, 5, 7.5, 10)
- Evaluate ONLY vocabulary diversity, range, and appropriateness
- Ignore grammar and spelling issues**"""

    def _get_user_prompt(
        self, 
        user_text: str,
        context: str = "",
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """Build prompt with conversation context"""
        
        prompt = "**CONVERSATION CONTEXT:**\n"
        if context:
            prompt += f"Topic: {context}\n\n"
        
        if conversation_history:
            prompt += "Previous conversation:\n"
            for turn in conversation_history[-5:]:  # Last 5 turns
                role = turn.get('role', 'unknown')
                content = turn.get('content', '')
                if role == 'user':
                    prompt += f"User: {content}\n"
                elif role == 'ai':
                    prompt += f"AI: {content}\n"
            prompt += "\n"
        
        prompt += f"**CURRENT USER RESPONSE:**\n{user_text}\n\n"
        
        prompt += """**TASK:**
Analyze the vocabulary in the current user response considering the conversation context.
Return your analysis following the schema with:
1. score (0-10) based on the rubric above
2. range_level (extremely_limited/limited/reasonable/wide/very_wide)
3. topic_breadth (no_response/basic_facts/simple_facts/diverse_facts/very_diverse)
4. precision_level (very_low/low/moderate/high/very_high)
5. vocabulary_list: notable words with level and context
6. assessment: detailed Vietnamese explanation

Consider:
- Vocabulary variety and sophistication across the conversation
- Range of topics discussed
- Precision and appropriateness of word choice
- Level of vocabulary (basic vs intermediate vs advanced)

**IMPORTANT: 
- Provide score as 0-10 scale (e.g., 1, 5.5, 8, 10)
- Focus ONLY on vocabulary assessment
- Do NOT penalize for grammar or spelling errors**"""

        return prompt
    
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