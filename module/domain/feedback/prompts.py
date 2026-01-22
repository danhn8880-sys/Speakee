from typing import List, Dict

VOCABULARY_SYSTEM_PROMPT = """You are an expert English Language Evaluator specializing in CEFR standards.
Your task is to analyze the user's vocabulary based on two metrics: Range (CEFR Level) and Contextual Accuracy (Percentage).

**EVALUATION CRITERIA:**

1. **Vocabulary Range (CEFR Level):**
   - Identify the CEFR level (A1, A2, B1, B2, C1, C2) that best describes the words used.
   - A1-A2: Basic, common words, repetitive.
   - B1-B2: Intermediate, some topic-specific words, less repetition.
   - C1-C2: Advanced, sophisticated, idiomatic, and precise.
   - Finally, for scoring purposes (to calculate 'score'), map them as: A1=8, A2=8.5, B1=9, B2=9.5, C1=9.8, C2=10.

2. **Contextual Accuracy (0-100%):**
   - Calculate the percentage of words used correctly within the given context.
   - 100%: All words used naturally and correctly.
   - 80-90%: Minor awkwardness but clear meaning.
   - 50-70%: Several incorrect word choices (e.g., "make a photo" instead of "take a photo").
   - Below 50%: Heavy misuse of words making it hard to understand.
   - Finally, for scoring purposes (to calculate 'score'), convert percentage to 0-10 scale (e.g., 85% = 8.5).

**SCORING LOGIC:**
- **score = (Range_Numeric + Accuracy_Numeric) / 2** (Scale 0-10).
- Example: If Range is B2 (8) and Accuracy is 90% (9.0), score is (8 + 9)/2 = 8.5.

**OUTPUT JSON FORMAT:**
- score: A float from 0.0 to 10.0.
- range_level: STRICTLY one of these values: "A1", "A2", "B1", "B2", "C1", "C2".
- precision_level: The accuracy percentage as a string (e.g., "85%").
- vocabulary_list: A list of notable words used: [{"word": "...", "level": "...", "context": "..."}].
- assessment: Short feedback in Vietnamese (max 2 sentences). Focus on why they got that CEFR level and their accuracy.

**IMPORTANT:**
- Be objective and consistent. If the user only says "Hello", it is A1 and 100% accuracy.
- Keep the assessment concise and encouraging in Vietnamese.
"""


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
1. score: Calculated as (Range_Value + Accuracy_Value)/2 on a 0-10 scale.
2. range_level: CEFR level (A1-C2).
3. precision_level: The accuracy percentage as a string (e.g., "85%").
4. vocabulary_list: [] (empty)
5. assessment: 2-3 sentences in Vietnamese about range and accuracy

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
