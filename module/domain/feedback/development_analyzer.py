"""
Development Analyzer - Đánh giá sự phát triển trong giao tiếp
Phân tích theo rubric: Response relevance & development, Communication maintenance
"""

import asyncio
from typing import List, Dict
from pydantic import BaseModel
from loguru import logger
from module.domain.agent.agent import Agent
from module.schema.feedback import DevelopmentFeedback, VocabularyDetail
from module.domain.feedback.prompts import (
    DEVELOPMENT_SYSTEM_PROMPT,
    construct_development_user_prompt
)


class DevelopmentAnalysisResult(BaseModel):
    """Kết quả phân tích development từ LLM"""
    response_relevance: float  # 0-10: Độ liên quan và phát triển ý tưởng
    communication_maintenance: float  # 0-10: Khả năng duy trì hội thoại
    idea_development_quality: float  # 0-10: Chất lượng phát triển ý tưởng
    vocabulary_list: List[Dict[str, str]]  # [{"word": "...", "level": "...", "context": "..."}]
    suggestions: List[str]
    support_needed: str  # "none", "minimal", "occasional", "frequent", "constant"


class DevelopmentAnalyzer:
    """
    Đánh giá Development theo rubric:
    1. Response Relevance & Idea Development
    2. Communication Maintenance (dựa vào AI support)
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
        ai_text: str = "",
        context: str = "",
        conversation_history: List[Dict[str, str]] = None
    ) -> DevelopmentFeedback:
        """
        Phân tích development của user với context từ conversation history
        
        Args:
            user_text: Text người dùng nói (current turn)
            ai_text: Text AI trả lời (để đánh giá mức độ hỗ trợ)
            context: Ngữ cảnh cuộc hội thoại (scenario description)
            conversation_history: Lịch sử 3-5 turns gần nhất [{'role': 'user/ai', 'content': '...'}]
            
        Returns:
            DevelopmentFeedback object
        """
        try:
            if not user_text or not user_text.strip():
                return self._get_empty_feedback()
            
            logger.info(f"🧠 Analyzing development for text: {user_text[:100]}...")
            if conversation_history:
                logger.info(f"   With conversation context: {len(conversation_history)} previous turns")
            
            system_prompt = DEVELOPMENT_SYSTEM_PROMPT
            user_prompt = construct_development_user_prompt(user_text, ai_text, context, conversation_history)
            
            # Call LLM với structured output
            result = await self.llm_client.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=DevelopmentAnalysisResult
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
            
            # Calculate overall score theo rubric (0-10 scale)
            score = self._calculate_score_rubric(
                result.response_relevance,
                result.communication_maintenance,
                result.idea_development_quality
            )
            
            logger.info(f"✅ Development analysis: score={score:.2f}/10")
            
            return DevelopmentFeedback(
                score=score,
                response_relevance=result.response_relevance,
                communication_maintenance=result.communication_maintenance,
                idea_development_quality=result.idea_development_quality,
                suggestions=result.suggestions
            )
            
        except Exception as e:
            logger.error(f"❌ Development analysis failed: {e}", exc_info=True)
            return self._get_empty_feedback()
    
    def _calculate_score_rubric(
        self,
        relevance: float,
        maintenance: float,
        development: float
    ) -> float:
        """
        Tính điểm theo rubric (0-10 scale)
        
        Rubric mapping:
        - 9-10: Always relevant, fully develops ideas, needs no/very little support
        - 7-8: Mostly relevant, develops most ideas, occasional support needed
        - 5-6: Some relevant, develops some ideas, frequent support needed
        - 3-4: Some irrelevant, rarely develops ideas, struggles despite support
        - 1-2: Very short isolated responses, cannot maintain communication
        - 0: No response
        """
        # Trọng số: Response/Development (60%), Maintenance (40%)
        composite = (
            relevance * 0.30 +
            development * 0.30 +
            maintenance * 0.40
        )
        
        return round(composite, 1)
    
    def _get_system_prompt(self) -> str:
        return """You are an expert English language evaluator following a specific DEVELOPMENT rubric.

Evaluate based on these TWO main criteria:

**1. Response Relevance & Idea Development (0-10)**
- 9-10: Always responds relevantly and FULLY develops ideas
- 7-8: Responds relevantly and develops MOST ideas
- 5-6: Responds relevantly and develops SOME ideas
- 3-4: Some irrelevant responses, RARELY develops ideas
- 1-2: Very short, isolated responses with no development
- 0: No response

**2. Communication Maintenance (0-10)** - Based on AI support needed
- 9-10: Needs NO or VERY LITTLE support to maintain conversation
- 7-8: Needs OCCASIONAL support to maintain conversation
- 5-6: Needs FREQUENT support to maintain conversation
- 3-4: Struggles to maintain communication DESPITE frequent support
- 1-2: CANNOT maintain communication despite frequent support
- 0: No communication

**3. Idea Development Quality (0-10)** - Supporting metric
- How well ideas are explained, examples given, opinions expressed
- Depth of content and elaboration

Also identify:
- Notable vocabulary (basic/intermediate/advanced)
- Support level: "none"/"minimal"/"occasional"/"frequent"/"constant"
- 2-3 specific suggestions

Analyze the AI's text to determine support level (e.g., many prompting questions = frequent support)."""
    
    def _get_user_prompt(self, user_text: str, ai_text: str, context: str, conversation_history: List[Dict[str, str]] = None) -> str:
        prompt = """Analyze this conversation for DEVELOPMENT assessment:

"""
        
        # Add conversation history for context
        if conversation_history and len(conversation_history) > 0:
            prompt += "**Previous conversation (for context):**\n"
            for i, turn in enumerate(conversation_history[-5:]):  # Last 5 turns
                role = turn.get('role', 'unknown').upper()
                content = turn.get('content', '')
                prompt += f"{role}: {content}\n"
            prompt += "\n"
        
        prompt += f"""**User's current response:**
{user_text}
"""
        if ai_text:
            prompt += f"""
**AI's current message (to assess support level):**
{ai_text}
"""
        
        if context:
            prompt += f"""
**Context/Topic:**
{context}
"""
        
        prompt += """
Provide your analysis with these exact fields:
- response_relevance: (float 0-10) How relevant and on-topic is the response?
- communication_maintenance: (float 0-10) How well maintains conversation? (Consider AI support level)
- idea_development_quality: (float 0-10) How well are ideas developed/explained?
- vocabulary_list: Notable words as [{"word": "...", "level": "basic/intermediate/advanced", "context": "..."}]
- suggestions: List of 2-3 specific improvement suggestions **IN VIETNAMESE** (e.g., ["Hãy phát triển ý tưởng của bạn với nhiều chi tiết hơn", "Thử đưa ra ví dụ cụ thể để minh họa ý kiến"])
- support_needed: One of ["none", "minimal", "occasional", "frequent", "constant"]

Consider the FULL CONVERSATION CONTEXT:
- Does user build on previous ideas or start new unrelated topics?
- Look at conversation history to see if ideas are developed across multiple turns
- If AI asks many follow-up questions → user needs more support
- If AI provides examples/prompts → user needs support  
- If conversation flows naturally with user elaborating without prompts → minimal support
- Short responses with no elaboration across multiple turns → low development score
- User who develops ideas with details, examples, reasons → high development score"""
        
        return prompt
    
    def _get_empty_feedback(self) -> DevelopmentFeedback:
        """Trả về feedback rỗng khi có lỗi"""
        return DevelopmentFeedback(
            score=0.0,
            response_relevance=0.0,
            communication_maintenance=0.0,
            idea_development_quality=0.0,
            suggestions=["Hãy cung cấp câu trả lời để tiếp tục cuộc hội thoại."]
        )


# Test function
async def test_development_analyzer():
    """Test the DevelopmentAnalyzer with rubric"""
    analyzer = DevelopmentAnalyzer()
    
    # Test 1: Short isolated response (1-2 marks)
    print("=" * 70)
    print("Test 1: Short isolated response (Expected: 1-2/10 = 10-20/100)")
    print("=" * 70)
    user1 = "Yes."
    ai1 = "Can you tell me more about why you think that? What are your reasons?"
    result1 = await analyzer.analyze(user1, ai1)
    
    print(f"User: {user1}")
    print(f"AI: {ai1}")
    print(f"Score: {result1.score}/100")
    print(f"Response Relevance: {result1.response_relevance}/10")
    print(f"Communication Maintenance: {result1.communication_maintenance}/10")
    print(f"Idea Development: {result1.idea_development_quality}/10")
    print(f"Suggestions: {result1.suggestions}")
    
    # Test 2: Some development with frequent support (5-6 marks)
    print("\n" + "=" * 70)
    print("Test 2: Some development, needs support (Expected: 5-6/10 = 50-60/100)")
    print("=" * 70)
    user2 = "I like reading books. It's interesting."
    ai2 = "That's nice! What kind of books do you enjoy? Can you give me an example?"
    result2 = await analyzer.analyze(user2, ai2)
    
    print(f"User: {user2}")
    print(f"AI: {ai2}")
    print(f"Score: {result2.score}/100")
    print(f"Response Relevance: {result2.response_relevance}/10")
    print(f"Communication Maintenance: {result2.communication_maintenance}/10")
    print(f"Idea Development: {result2.idea_development_quality}/10")
    
    # Test 3: Good development, occasional support (7-8 marks)
    print("\n" + "=" * 70)
    print("Test 3: Good development (Expected: 7-8/10 = 70-80/100)")
    print("=" * 70)
    user3 = """I really enjoy science fiction books because they explore fascinating concepts 
    about the future and technology. For example, I recently read a book about artificial intelligence 
    that made me think about how technology might change our lives."""
    ai3 = "Interesting perspective! Which book was that?"
    result3 = await analyzer.analyze(user3, ai3)
    
    print(f"User: {user3[:80]}...")
    print(f"AI: {ai3}")
    print(f"Score: {result3.score}/100")
    print(f"Response Relevance: {result3.response_relevance}/10")
    print(f"Communication Maintenance: {result3.communication_maintenance}/10")
    print(f"Idea Development: {result3.idea_development_quality}/10")
    
    # Test 4: Excellent development, no support needed (9-10 marks)
    print("\n" + "=" * 70)
    print("Test 4: Excellent development (Expected: 9-10/10 = 90-100/100)")
    print("=" * 70)
    user4 = """I believe that implementing sustainable practices in our daily lives is crucial 
    for environmental preservation. We need to consider the long-term consequences of our actions 
    and prioritize renewable resources over finite ones. For instance, I've started using public 
    transportation and reducing plastic consumption, which not only helps the environment but also 
    sets a positive example for others in my community."""
    ai4 = "That's a comprehensive view."
    result4 = await analyzer.analyze(user4, ai4)
    
    print(f"User: {user4[:100]}...")
    print(f"AI: {ai4}")
    print(f"Score: {result4.score}/100")
    print(f"Response Relevance: {result4.response_relevance}/10")
    print(f"Communication Maintenance: {result4.communication_maintenance}/10")
    print(f"Idea Development: {result4.idea_development_quality}/10")
    
    print("\n✅ All tests completed!")


if __name__ == "__main__":
    asyncio.run(test_development_analyzer())