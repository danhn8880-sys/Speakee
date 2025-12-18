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
    score: float  # 0-100 điểm theo rubric
    range_level: str  # "extremely_limited", "limited", "reasonable", "wide", "very_wide"
    topic_breadth: str  # "no_response", "basic_facts", "simple_facts", "diverse_facts", "very_diverse"
    precision_level: str  # "none", "low", "moderate", "high", "very_high"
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
            
            # Convert vocabulary_list to VocabularyDetail objects
            vocabulary_used = [
                VocabularyDetail(
                    word=v.get("word", ""),
                    level=v.get("level", "basic"),
                    context=v.get("context", "")
                )
                for v in result.vocabulary_list
            ]
            
            logger.info(f"✅ Vocabulary analysis: score={result.score:.1f}/100, range={result.range_level}")
            
            return VocabularyFeedback(
                score=result.score,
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

**IMPORTANT: Focus ONLY on VOCABULARY assessment. Do NOT evaluate grammar, spelling, or sentence structure.**

Evaluate based on these THREE core vocabulary criteria:

**VOCABULARY SCORING RUBRIC (0-100)**

**90-100 (Excellent)**
- Topic breadth: Can discuss a WIDE RANGE of topics with varied vocabulary
- Vocabulary range: VERY WIDE variety - sophisticated, varied expressions, rich word choices
- Word choice precision: Uses words with HIGH PRECISION, nuance, and appropriate context

**70-89 (Good)**
- Topic breadth: Can discuss diverse topics with good vocabulary
- Vocabulary range: WIDE variety - good range of different words and expressions
- Word choice precision: Selects appropriate and suitable words for context

**50-69 (Satisfactory)**
- Topic breadth: Can discuss simple topics with adequate vocabulary
- Vocabulary range: REASONABLE variety - adequate but mostly basic words
- Word choice precision: Generally appropriate word choices with some repetition

**30-49 (Limited)**
- Topic breadth: Can only discuss very basic topics with limited vocabulary
- Vocabulary range: LIMITED variety - repetitive, relies heavily on basic words
- Word choice precision: Word choices are often too simple or repetitive

**10-29 (Very Limited)**
- Topic breadth: Struggles with even basic topics due to vocabulary limitations
- Vocabulary range: EXTREMELY LIMITED - very few different words, heavy repetition
- Word choice precision: Very basic or inappropriate word choices

**0 (No Response)**
- No answer provided

**RANGE LEVELS:**
- very_wide: Sophisticated, varied, rich vocabulary (90-100)
- wide: Good variety, diverse word choices (70-89)
- reasonable: Adequate variety but basic (50-69)
- limited: Repetitive, limited word choices (30-49)
- extremely_limited: Very few words, heavy repetition (10-29)

**TOPIC BREADTH:**
- very_diverse: Wide range of topics with rich vocabulary (90-100)
- diverse_facts: Good range of topics with varied vocabulary (70-89)
- simple_facts: Simple topics with adequate vocabulary (50-69)
- basic_facts: Very basic topics with limited vocabulary (30-49)
- no_response: No/minimal response (0-29)

**PRECISION LEVELS:**
- very_high: Sophisticated, nuanced, context-appropriate word choices (90-100)
- high: Appropriate and suitable word selections (70-89)
- moderate: Generally appropriate, some repetition (50-69)
- low: Basic or repetitive word choices (30-49)
- none: Very limited or no variety (0-29)

**VOCABULARY LIST:**
Identify notable vocabulary items with:
- word: The actual word/phrase used
- level: "basic", "intermediate", or "advanced"
- context: The sentence containing the word

**ASSESSMENT (in Vietnamese):**
Provide a detailed assessment in Vietnamese explaining:
- Đa dạng và phong phú của từ vựng được sử dụng
- Sự phù hợp của các từ vựng trong ngữ cảnh
- Các từ vựng nổi bật (đơn giản hay nâng cao)
- Gợi ý để mở rộng vốn từ vựng

**Remember: Evaluate ONLY vocabulary diversity, range, and appropriateness. Ignore grammar and spelling issues.**"""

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
1. score (0-100) based on the rubric
2. range_level (extremely_limited/limited/reasonable/wide/very_wide)
3. topic_breadth (no_response/basic_facts/simple_facts/diverse_facts/very_diverse)
4. precision_level (none/low/moderate/high/very_high)
5. vocabulary_list: notable words with level and context
6. assessment: detailed Vietnamese explanation

Consider:
- Vocabulary variety and sophistication across the conversation
- Range of topics discussed
- Precision and appropriateness of word choice
- Level of vocabulary (basic vs intermediate vs advanced)

**IMPORTANT: Focus ONLY on vocabulary assessment. Do NOT penalize for grammar or spelling errors.**"""

        return prompt
    
    def _get_empty_feedback(self) -> VocabularyFeedback:
        """Return empty feedback when no valid text"""
        return VocabularyFeedback(
            score=0.0,
            range_level="extremely_limited",
            topic_breadth="no_response",
            precision_level="none",
            vocabulary_used=[],
            assessment="Không có phản hồi hoặc phản hồi quá ngắn để đánh giá."
        )
