<!-- dea69a0e-5de0-4cca-b9bf-c42d5505b6d0 e5528c6b-77da-4c63-bf2c-2874c90e1906 -->
# Hệ thống AI Practice Conversation

## 1. PostgreSQL Database Schema

### Tables & Relationships

**Table: users**

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(255) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Table: scenarios**

```sql
CREATE TABLE scenarios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    language VARCHAR(10) DEFAULT 'vi',
    context JSONB,
    role VARCHAR(50),
    questions JSONB,
    sample_structures JSONB,
    vocabulary JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scenarios_user_id ON scenarios(user_id);
CREATE INDEX idx_scenarios_created_at ON scenarios(created_at DESC);
```

**Table: conversations**

```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scenario_id UUID NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL,
    status VARCHAR(50) DEFAULT 'active',
    context_summary TEXT,
    message_count INT DEFAULT 0,
    last_summary_at_count INT DEFAULT 0,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    metadata JSONB
);

CREATE INDEX idx_conversations_scenario_id ON conversations(scenario_id);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
```

**Table: messages**

```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender_type VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    audio_url VARCHAR(500),
    is_relevant BOOLEAN,
    ai_feedback TEXT,
    token_count INT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at);
```

**Files:** `database/schema.sql`, `database/migrations/001_initial.sql`

## 2. Context Management Strategy (Max 8000 Tokens)

### Token Budget Allocation

```
System Prompt + Role Prompt:      ~800 tokens   (10%)
Scenario Context:                 ~600 tokens   (7.5%)
Conversation Summary:             ~800 tokens   (10%)
Recent Messages (5-7 turns):     ~2500 tokens   (31%)
Response Generation Space:       ~2000 tokens   (25%)
Safety Buffer:                   ~1300 tokens   (16.5%)
```

### Hybrid Strategy: Summarization + Sliding Window

**File: services/context_manager.py**

```python
class ContextManager:
    MAX_TOKENS = 8000
    RECENT_MESSAGES_COUNT = 6  # 6 messages = 3 turns (user+ai)
    SUMMARY_TRIGGER = 10  # Summarize every 10 messages
    
    def prepare_context(self, conversation_id: str) -> dict:
        """
        Chuẩn bị context để gửi cho LLM
        Returns: {
            'system_prompt': str,
            'scenario_context': dict,
            'summary': str,
            'recent_messages': List[dict],
            'total_tokens': int
        }
        """
    
    def count_tokens(self, text: str) -> int:
        """Đếm tokens bằng tiktoken hoặc heuristic (4 chars = 1 token)"""
    
    def summarize_messages(self, messages: List[dict]) -> str:
        """Sử dụng LLM để tóm tắt batch messages cũ"""
    
    def should_summarize(self, conversation: dict) -> bool:
        """Check nếu cần summarize (mỗi 10 msgs hoặc token > 6000)"""
```

### Context Structure Gửi Cho LLM

```
┌─────────────────────────────────────────────┐
│ System Prompt (Role Instructions)          │  ~800 tokens
├─────────────────────────────────────────────┤
│ Scenario Context                            │  ~600 tokens
│ - Goal: [thuyết trình dự án Vinamilk]      │
│ - Setting: [meeting room, formal]          │
│ - Key points: [...]                        │
├─────────────────────────────────────────────┤
│ Conversation Summary (nếu có)               │  ~800 tokens
│ "Trong 5 turns đầu, candidate đã..."       │
├─────────────────────────────────────────────┤
│ Recent Messages (sliding window)            │  ~2500 tokens
│ Message -5: User: "..."                     │
│ Message -4: AI: "..."                       │
│ Message -3: User: "..."                     │
│ Message -2: AI: "..."                       │
│ Message -1: User: "..."                     │
├─────────────────────────────────────────────┤
│ Current User Message                        │  ~300 tokens
└─────────────────────────────────────────────┘
Total: ~5000 tokens → Leave 3000 for response
```

### Auto-Summarization Logic

1. **Trigger conditions:**
2. **Summarization process:**
3. **Summary format:**
```
"Conversation progress (Messages 1-10):
- User discussed their project goals for Vinamilk
- AI asked about target audience and budget
- User provided details about demographics
- AI suggested marketing channels
Key points to remember: [...]"
```


## 3. Pydantic Data Models

### File: schemas/scenario.py

```python
class ScenarioRole(str, Enum):
    BOSS = "BOSS"
    COLLEAGUE = "COLLEAGUE"
    INTERVIEWER = "INTERVIEWER"

class ScenarioCreateRequest(BaseModel):
    content: str
    language: str = "vi"

class QuestionSuggestion(BaseModel):
    question: str
    difficulty: str
    category: str

class VocabularyItem(BaseModel):
    term: str
    definition: str
    example: str

class ScenarioAnalysis(BaseModel):
    scenario_id: str
    context: dict
    suggested_role: ScenarioRole
    questions: List[QuestionSuggestion]
    sample_structures: List[str]
    vocabulary: List[VocabularyItem]
```

### File: schemas/conversation.py

```python
class MessageRequest(BaseModel):
    content: Optional[str]
    audio_base64: Optional[str]

class MessageResponse(BaseModel):
    ai_message: str
    audio_base64: Optional[str]
    is_relevant: bool
    feedback: Optional[str]
    token_usage: dict  # {'prompt': X, 'completion': Y}

class ConversationCreate(BaseModel):
    scenario_id: str
    role: ScenarioRole

class ConversationContext(BaseModel):
    system_prompt: str
    scenario_context: dict
    summary: Optional[str]
    recent_messages: List[dict]
    total_tokens: int
```

## 4. AI Core Services

### File: services/ai_service.py

**Class: ScenarioAnalyzer**

- `analyze_scenario(content: str, language: str) -> ScenarioAnalysis`
- Sử dụng LangChainClient với structured output
- Phân tích: context, mục tiêu, suggest role
- Generate: 5-7 questions, 3-5 structures, 10-15 vocabulary

**Class: ConversationManager**

- `start_conversation(scenario_id: str, role: ScenarioRole) -> str`
- `generate_response(context: ConversationContext, user_message: str) -> str`
- Đóng vai tự nhiên, follow user's lead
- Dynamic prompting based on conversation state

**Class: RelevanceChecker**

- `check_relevance(question: str, answer: str) -> Tuple[bool, str]`
- LLM judge có câu trả lời liên quan không
- Return: (is_relevant, feedback_message)

### File: services/context_manager.py

**Class: ContextManager** (Chi tiết ở section 2)

- `prepare_context(conversation_id: str) -> ConversationContext`
- `count_tokens(text: str) -> int`
- `summarize_messages(messages: List) -> str`
- `should_summarize(conversation: dict) -> bool`

### File: services/stt_service.py

```python
class STTService:
    def __init__(self):
        self.stt_model = WisherBase()
    
    async def transcribe(audio_base64: str) -> str:
        # Decode, save temp, call STT, cleanup, return text
```

### File: services/tts_service.py

```python
class TTSService:
    def __init__(self):
        self.tts_engine = HiggsAudioServeEngine(...)
    
    async def synthesize(text: str, emotion: str = "neutral") -> str:
        # Generate audio, return base64
```

## 5. Cấu trúc Thư mục

```
/home/nguyenhuynh/Documents/english-ai/ai/
├── database/
│   ├── schema.sql
│   └── migrations/
│       └── 001_initial.sql
├── schemas/
│   ├── __init__.py
│   ├── scenario.py
│   └── conversation.py
├── services/
│   ├── __init__.py
│   ├── ai_service.py          (Analyzer, Manager, Checker)
│   ├── context_manager.py     (NEW: Context management)
│   ├── stt_service.py
│   └── tts_service.py
├── prompts/
│   ├── scenario_analyzer.txt
│   ├── summarizer.txt          (NEW: Summarization prompt)
│   ├── boss_role.txt
│   ├── colleague_role.txt
│   ├── interviewer_role.txt
│   └── relevance_checker.txt
├── config/
│   ├── __init__.py
│   └── settings.py
├── utils/
│   ├── __init__.py
│   └── token_counter.py       (NEW: Token counting utilities)
├── requirements.txt
└── README.md
```

## 6. Integration Workflow

### 1. Tạo Scenario

- BE: POST với scenario content
- Call: `ScenarioAnalyzer.analyze_scenario()`
- Save to DB `scenarios` table
- Return: analysis results

### 2. Start Conversation

- BE: POST với scenario_id, role
- Call: `ConversationManager.start_conversation()`
- Save conversation + first AI message
- Return: conversation_id, first_message

### 3. User Message (Core Flow với Context Management)

```python
# BE receives user message
1. If audio: transcribe via STTService
2. ContextManager.prepare_context(conversation_id)
   → Check if need summarization
   → If yes: summarize old messages, update DB
   → Build context structure
3. RelevanceChecker.check_relevance()
4. If relevant:
   ConversationManager.generate_response(context, user_msg)
5. TTSService.synthesize(ai_response)
6. Save messages to DB với token_count
7. Update conversation.message_count
8. Return response + audio
```

## 7. Sample SQL Queries

```sql
-- Lấy recent messages cho sliding window
SELECT * FROM messages 
WHERE conversation_id = $1 
ORDER BY created_at DESC 
LIMIT 6;

-- Lấy old messages cần summarize
SELECT * FROM messages m
JOIN conversations c ON m.conversation_id = c.id
WHERE c.id = $1 
  AND m.id NOT IN (
    SELECT id FROM messages 
    WHERE conversation_id = $1 
    ORDER BY created_at DESC 
    LIMIT 6
  )
ORDER BY m.created_at ASC;

-- Check nếu cần summarize
SELECT 
    message_count, 
    last_summary_at_count,
    (message_count - last_summary_at_count) >= 10 as should_summarize
FROM conversations 
WHERE id = $1;
```

## 8. Key Design Decisions

✅ **Context Budget:** 8000 tokens với clear allocation

✅ **Hybrid Strategy:** Summary + sliding window

✅ **Auto-summarization:** Every 10 messages hoặc khi vượt threshold

✅ **Token Tracking:** Lưu token_count mỗi message để optimize

✅ **DB Storage:** Full history in DB, truncated context for LLM

✅ **Graceful Degradation:** Nếu vượt limit → force summarize hoặc truncate

## 9. ScenarioAnalyzer - Chi tiết Implementation

### Class Overview

`ScenarioAnalyzer` phân tích input người dùng để tạo scenario hoàn chỉnh với suggestions chi tiết.

### Core Method: analyze_scenario()

```python
async def analyze_scenario(
    content: str,
    language: str,
    user_id: str
) -> ScenarioAnalysis
```

**Input Example:**

```python
content = "Ngày mai em cần thuyết trình dự án marketing cho Vinamilk"
language = "vi"
user_id = "uuid-string"
```

### Process Flow

```
1. Validate Input
   ├─ Min 10 chars, max 1000 chars
   └─ Check language in ['vi', 'en']

2. Build LLM Prompt
   ├─ System prompt (role + instructions)
   └─ User prompt (scenario content)

3. Call LangChainClient
   ├─ With structured output schema
   └─ Max completion tokens: 3000

4. Parse Response
   ├─ Validate structured output
   ├─ Generate UUID if missing
   └─ Enrich with metadata

5. Save to Database
   ├─ Insert into scenarios table
   └─ Store JSONB fields

6. Return ScenarioAnalysis object
```

### LLM Prompt Engineering

**System Prompt:**

```python

system_prompt = f"""Bạn là chuyên gia phân tích tình huống giao tiếp chuyên nghiệp.

Nhiệm vụ: Phân tích tình huống và tạo gợi ý chi tiết để người học luyện tập.
Ngôn ngữ phản hồi: {language}

## Quy trình phân tích:

1. Context Analysis:
- Formality level (formal/semi-formal/informal)
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        - Industry domain (marketing, tech, finance, education, etc)- Setting (meeting room, office, video call, phone, etc)- Participants (who's involved)- Key discussion points
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                

2. Communication Goal:
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        - Primary objective (persuade, inform, negotiate, report, discuss)- Desired outcome- Potential challenges
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        

3. Role Recommendation:
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        - BOSS: Nếu cần báo cáo, xin phê duyệt, thuyết phục cấp trên- COLLEAGUE: Nếu cần thảo luận ngang hàng, hợp tác- INTERVIEWER: Nếu là phỏng vấn xin việc hoặc đánh giá
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        

4. Challenge Level:
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        - beginner: Tình huống đơn giản, ít yếu tố phức tạp
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        - intermediate: Cần chuẩn bị trung bình, có yếu tố thuyết phục
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        - advanced: Phức tạp, nhiều stakeholders, high stakes

## Output Requirements:

**Questions (5-7 câu):**
- Mix difficulty: 2 easy, 3 medium, 2 hard
- Mix category: technical, behavioral, situational
- Realistic và liên quan đến scenario
- Có suggested answer structure cho mỗi câu

**Answer Structures (3-5 templates):**
- STAR Method (Situation-Task-Action-Result)
- Direct Answer (Hook-Main Point-Details-Conclusion)
- Story-telling (Context-Conflict-Resolution)
- Data-driven (Insight-Data-Implication)
- Persuasive (Problem-Solution-Benefits-CTA)

**Vocabulary (10-15 items):**
- Industry-specific terms
- Common collocations
- Professional phrases
- Mix difficulty: 5 basic, 7 intermediate, 3 advanced
- Include pronunciation guide (IPA)

**Additional Tips (3-5 items):**
- Practical advice cho specific scenario
- Common mistakes to avoid
- Cultural considerations (nếu cần)
"""

user_prompt = f"Tình huống cần phân tích:\n\n{content}"
```

### Structured Output Schema

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class ScenarioRole(str, Enum):
    BOSS = "BOSS"
    COLLEAGUE = "COLLEAGUE"
    INTERVIEWER = "INTERVIEWER"

class ContextAnalysis(BaseModel):
    formality: str = Field(..., description="formal/semi-formal/informal")
    industry: str = Field(..., description="e.g. marketing, tech, finance")
    setting: str = Field(..., description="e.g. meeting room, office, video call")
    participants: List[str] = Field(..., description="e.g. ['you', 'boss', 'team']")
    key_points: List[str] = Field(..., description="Main discussion points")

class QuestionSuggestion(BaseModel):
    question: str
    difficulty: str = Field(..., description="easy/medium/hard")
    category: str = Field(..., description="technical/behavioral/situational")
    suggested_answer_structure: str = Field(..., description="e.g. STAR, Direct")

class AnswerStructure(BaseModel):
    name: str = Field(..., description="e.g. STAR Method")
    template: str = Field(..., description="Template with placeholders")
    when_to_use: str = Field(..., description="Guidance on usage")
    example: str = Field(..., description="Concrete example")

class VocabularyItem(BaseModel):
    term: str
    definition: str
    example_sentence: str
    pronunciation: Optional[str] = Field(None, description="IPA notation")
    difficulty: str = Field(..., description="basic/intermediate/advanced")

class ScenarioAnalysis(BaseModel):
    scenario_id: str
    original_content: str
    language: str
    context: ContextAnalysis
    communication_goal: str
    suggested_role: ScenarioRole
    challenge_level: str = Field(..., description="beginner/intermediate/advanced")
    questions: List[QuestionSuggestion] = Field(..., min_items=5, max_items=7)
    answer_structures: List[AnswerStructure] = Field(..., min_items=3, max_items=5)
    vocabulary: List[VocabularyItem] = Field(..., min_items=10, max_items=15)
    additional_tips: List[str] = Field(..., min_items=3, max_items=5)
```

### Implementation Code

```python
import uuid
from typing import Optional
from cllent_langchain import LangChainClient
from schemas.scenario import ScenarioAnalysis
from log import setup_logger

logger = setup_logger(__name__)

class ScenarioAnalyzer:
    def __init__(self):
        self.llm_client = LangChainClient(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.7,  # Creative but controlled
            max_completion_tokens=3000
        )
    
    async def analyze_scenario(
        self,
        content: str,
        language: str = "vi",
        user_id: Optional[str] = None
    ) -> ScenarioAnalysis:
        """
        Phân tích scenario và generate suggestions
        """
        try:
            # Validation
            self._validate_input(content, language)
            
            # Build prompts
            system_prompt = self._build_system_prompt(language)
            user_prompt = f"Tình huống cần phân tích:\n\n{content}"
            
            # Call LLM với structured output
            logger.info(f"Analyzing scenario: {content[:50]}...")
            response = await self.llm_client.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=ScenarioAnalysis
            )
            
            # Post-process
            if not response.scenario_id:
                response.scenario_id = str(uuid.uuid4())
            response.original_content = content
            response.language = language
            
            # Save to database
            if user_id:
                await self._save_to_db(response, user_id)
            
            logger.info(f"Analysis complete: {response.scenario_id}")
            return response
            
        except ValueError as e:
            logger.error(f"Validation error: {e}")
            raise
        except Exception as e:
            logger.error(f"Analysis failed: {e}", exc_info=True)
            raise RuntimeError("Failed to analyze scenario")
    
    def _validate_input(self, content: str, language: str):
        """Validate input parameters"""
        if not content or len(content.strip()) < 10:
            raise ValueError("Content too short (minimum 10 characters)")
        if len(content) > 1000:
            raise ValueError("Content too long (maximum 1000 characters)")
        if language not in ['vi', 'en']:
            raise ValueError("Language must be 'vi' or 'en'")
    
    def _build_system_prompt(self, language: str) -> str:
        """Build system prompt (see detailed version above)"""
        # Return the full system prompt from above
        pass
    
    async def _save_to_db(self, analysis: ScenarioAnalysis, user_id: str):
        """Save analysis to PostgreSQL"""
        import json
        import asyncpg
        from config.settings import DATABASE_URL
        
        conn = await asyncpg.connect(DATABASE_URL)
        try:
            query = """
                INSERT INTO scenarios (
                    id, user_id, content, language, context, role,
                    questions, sample_structures, vocabulary,
                    created_at, updated_at
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9,
                    NOW(), NOW()
                )
            """
            await conn.execute(
                query,
                analysis.scenario_id,
                user_id,
                analysis.original_content,
                analysis.language,
                json.dumps(analysis.context.dict()),
                analysis.suggested_role.value,
                json.dumps([q.dict() for q in analysis.questions]),
                json.dumps([s.dict() for s in analysis.answer_structures]),
                json.dumps([v.dict() for v in analysis.vocabulary])
            )
            logger.info(f"Saved scenario {analysis.scenario_id} to database")
        finally:
            await conn.close()
```

### Usage in API Endpoint

```python
# In server/api/scenario_api.py
from fastapi import APIRouter, HTTPException
from schemas.scenario import ScenarioCreateRequest, ScenarioAnalysis
from services.ai_service import ScenarioAnalyzer

router = APIRouter()
analyzer = ScenarioAnalyzer()

@router.post("/scenarios", response_model=ScenarioAnalysis)
async def create_scenario(
    request: ScenarioCreateRequest,
    user_id: str  # From auth middleware
):
    """
    Tạo scenario mới và phân tích
    """
    try:
        analysis = await analyzer.analyze_scenario(
            content=request.content,
            language=request.language,
            user_id=user_id
        )
        return analysis
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Analysis failed")
```

### Example Input/Output

**Input:**

```json
{
  "content": "Ngày mai em cần thuyết trình dự án marketing cho Vinamilk, giới thiệu campaign tăng brand awareness cho sản phẩm sữa mới",
  "language": "vi"
}
```

**Output (excerpt):**

```json
{
  "scenario_id": "uuid-here",
  "context": {
    "formality": "formal",
    "industry": "marketing",
    "setting": "meeting room",
    "participants": ["you", "management team", "marketing director"],
    "key_points": [
      "Giới thiệu campaign concept",
      "Target audience analysis",
      "Budget allocation",
      "Expected outcomes"
    ]
  },
  "suggested_role": "BOSS",
  "challenge_level": "intermediate",
  "questions": [
    {
      "question": "Hãy giới thiệu tổng quan về campaign này?",
      "difficulty": "easy",
      "category": "technical",
      "suggested_answer_structure": "Direct"
    },
    {
      "question": "Target audience của campaign này là ai và tại sao?",
      "difficulty": "medium",
      "category": "technical",
      "suggested_answer_structure": "Data-driven"
    },
    {
      "question": "Nếu ngân sách bị cắt 30%, bạn sẽ điều chỉnh như thế nào?",
      "difficulty": "hard",
      "category": "situational",
      "suggested_answer_structure": "STAR"
    }
  ],
  "vocabulary": [
    {
      "term": "Brand awareness",
      "definition": "Mức độ nhận biết thương hiệu",
      "example_sentence": "Our campaign aims to increase brand awareness by 40%",
      "pronunciation": "brænd əˈwernəs",
      "difficulty": "basic"
    }
  ]
}
```

### To-dos

- [ ] Tạo cấu trúc thư mục (api/, database/, schemas/, services/, config/) và __init__.py files
- [ ] Tạo config/settings.py với MongoDB URI, LLM settings, và các cấu hình hệ thống
- [ ] Tạo database/connection.py và database/models.py cho MongoDB với motor (async driver)
- [ ] Tạo schemas/scenario.py và schemas/conversation.py với đầy đủ request/response models
- [ ] Implement ScenarioAnalyzer trong services/ai_service.py để phân tích input và sinh suggestions
- [ ] Implement ConversationManager để đóng vai và quản lý hội thoại tự nhiên
- [ ] Implement RelevanceChecker để kiểm tra câu trả lời có liên quan không
- [ ] Tạo services/stt_service.py và services/tts_service.py wrapper cho STT/TTS hiện có
- [ ] Implement api/routes/scenarios.py với POST /scenarios và GET /scenarios/{id}
- [ ] Implement api/routes/conversations.py với POST /conversations và POST /conversations/{id}/messages
- [ ] Implement api/routes/options.py cho GET samples/vocabulary/ideas endpoints
- [ ] Tạo api/main.py setup FastAPI app với routers, CORS, error handlers, MongoDB connection
- [ ] Tạo requirements.txt với tất cả dependencies cần thiết