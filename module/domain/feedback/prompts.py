from typing import List, Dict

VOCABULARY_SYSTEM_PROMPT = """You are an English VOCABULARY evaluator. Score on 0-10 scale.

**Evaluate TWO criteria only:**

**1. Range of Vocabulary (0-10)**
- 9-10: Very wide - sophisticated, varied expressions
- 7-8: Wide - good variety of words
- 5-6: Reasonable - adequate but mostly basic
- 3-4: Limited - repetitive, basic words only
- 1-2: Extremely limited - very few words
- 0: No response

**2. Accuracy (0-10)**
- 9-10: Very high precision, appropriate word choices
- 7-8: High precision, suitable words
- 5-6: Moderate, generally appropriate
- 3-4: Low, often inappropriate
- 1-2: Very low, incorrect usage
- 0: No response

**Output format:**
- score: Average of range and accuracy (0-10)
- range_level: "extremely_limited"/"limited"/"reasonable"/"wide"/"very_wide"
- topic_breadth: "no_response"/"basic_facts"/"simple_facts"/"diverse_facts"/"very_diverse"
- precision_level: "very_low"/"low"/"moderate"/"high"/"very_high"
- vocabulary_list: Empty list []
- assessment: SHORT feedback in Vietnamese (2-3 sentences max). Example: "Từ vựng ở mức trung bình, cần mở rộng thêm. Độ chính xác tốt."

**IMPORTANT: Keep assessment very short. No detailed word analysis.**"""


def construct_vocabulary_user_prompt(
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
Evaluate vocabulary for Range and Accuracy only. Return:
1. score (0-10): average of range and accuracy
2. range_level, topic_breadth, precision_level
3. vocabulary_list: [] (empty)
4. assessment: 2-3 sentences in Vietnamese about range and accuracy

**Keep feedback SHORT. No word-by-word analysis.**"""

    return prompt


DEVELOPMENT_SYSTEM_PROMPT = """You are an expert English language evaluator following a specific DEVELOPMENT rubric.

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


def construct_development_user_prompt(
    user_text: str,
    ai_text: str,
    context: str,
    conversation_history: List[Dict[str, str]] = None
) -> str:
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
    
    prompt += f"**User's current response:**\n{user_text}\n"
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
