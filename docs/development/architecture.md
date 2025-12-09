# 2. High-level architecture

## 2.1. Các thành phần chính

```mermaid
flowchart LR
    subgraph UserSide[User]
        FE[React Frontend<br/>HTTPS + WebSocket]
    end

    subgraph Backend[Backend Layer]
        BE[FastAPI Backend]
        ORM[(SQLAlchemy ORM)]
    end

    subgraph DBLayer[Database Layer]
        PG[(PostgreSQL)]
        MINIO[(MinIO S3 Storage)]
    end

    subgraph Messaging[Messaging & Worker]
        MQ[(Redis)]
        WORKER[Worker Service<br/>Background Processor]
    end

    subgraph AIServing[AI Serving]
        TRITON[Triton Inference Server<br/>gRPC]
    end

    %% User-side
    FE -->|HTTPS / WebSocket<br/>Send Request| BE
    BE -->|Send Response<br/>JSON / Stream| FE

    %% Backend <-> Database / Storage
    BE -->|ORM Write / Conn Pool| PG
    BE -->|ORM Read / Conn Pool| PG

    BE -->|Upload File| MINIO
    BE -->|Download File| MINIO

    ORM --> PG

    %% BE <-> MQ
    BE -->|Publish Msg| MQ

    %% Worker <-> MQ
    WORKER -->|Consume Msg| MQ

    %% Worker reading resources (added)
    WORKER -->|Read Input<br/> DB Query| PG
    WORKER -->|Read Input<br/> S3 Object| MINIO

    %% Worker writing result
    WORKER -->|Write Result| PG
    WORKER -->|Store Outputs| MINIO

    %% AI Serving
    BE -->|gRPC Request| TRITON
    BE <-->|gRPC Response| TRITON

    WORKER -->|gRPC Request| TRITON
    WORKER <-->|gRPC Response| TRITON

```

## 2.2. Các tầng trong code

```mermaid
---
config:
  layout: dagre
---
flowchart TB
    A["Client Request"] --> B["FastAPI Router"]
    B --> C["Service Layer (điều hướng logic và thực hiện các logic đơn giản)"] & A
    C --> D["Domain Model (khi logic khó => có thể tách và quản lý dưới dạng đối tượng)/Tương tác với Redis và Worker"] & B
    D --> E["Repository (gồm SQLAlchemy ORM/ Wrapper MinIO) thao tác trực tiếp với dữ liệu"] & C
    E --> F["DBLayer (PostgreSQL/MinIO)"] & D
    F --> E
```

## 2.3. Căn nhắc nếu yêu cầu mở rộng

- API Gateway / Reverse Proxy → routing, rate-limit
- Monitoring & Observability
    - **Prometheus** (metrics)
    - **Grafana** (dashboard)
    - **Loki / ELK (Elasticsearch–Logstash–Kibana)** (logging)
- CI/CD Pipeline → Auto-deploy backend, frontend, worker, Triton models.
- Caching Layer → caching, session
- Load Balancer

# 3. Chi tiết chức năng chính

## 3.1. Tạo custom scenario

### 3.1.1. Form nhập thông tin custom scenario

1. Thể loại ( Title scenario ) - Gợi ý + người dùng tự nhập (*)
2. AI - role (*)
3. User - role (*)
4. Extra information ( thông tin ngữ cảnh thêm ) 
5. Checklist Expectation ( list ) (add on, mặc định là 2, tối đa 4) 

### 3.1.2. Flow

```mermaid
sequenceDiagram
    participant User as 👤 User
    participant FE as 💻 Frontend
    participant BE as ⚙️ Backend
    participant AI as 🧠 Agent Service
    participant DB as 🗄️ Database

    User->>FE: Nhập thông tin vào Form (Custom Scenario)
    FE->>BE: POST /scenario (gửi dữ liệu form)
    BE->>AI: Gửi dữ liệu form để sinh kịch bản
    AI-->>BE: Trả về kịch bản đã được tạo
    BE->>DB: Lưu kịch bản và metadata vào cơ sở dữ liệu
    BE-->>FE: Phản hồi thành công (scenario_id, summary)
    FE-->>User: Hiển thị thông báo "Tạo kịch bản thành công"
```

## 3.2. Thu thập thông tin người dùng

### 3.2.1. Form thông tin người dùng

- Họ tên
- Job
- Tuổi
- Lý do tải app ( chọn những ý đã định nghĩa từ trước: ... )
- Level ( A1 , A2, B1, B2, C1, C2 )

### 3.2.2. Tracking tần suất, điểm số của người dùng

updating…

## 3.3. Giao tiếp với AI

### 3.3.1. Chi tiết yêu cầu

- Nếu người dùng thoát ra giữa chừng và quay lại ( trong 1p ) thì hỏi có muốn tiếp tục session không, nếu quá 1p thì tạo session mới.
- Nếu người dùng trả lời lạc đề câu hỏi thì AI sẽ báo lạc đề + giải thích chi tiết câu hỏi của mình.
- Gợi ý idea bằng cách gạch đầu dòng
- Feedback:
    - Lỗi sai về ngữ pháp
    - Lỗi sai về chỉnh tả/ dùng từ
    - Chấm điểm trôi chảy
    - Các ý nên sửa lại cho hay

### 3.3.2. Flow khởi tạo session

```mermaid
sequenceDiagram
    autonumber

    participant FE as Frontend (App/Web)
    participant BE as Backend (FastAPI)
    participant Cache as Redis 

    Note over FE: User mở màn hình hội thoại

    %% 1. FE yêu cầu tạo session
    FE->>BE: POST /session (user_id)
    BE->>DB: Query: lấy session cuối của user
    DB-->>BE: last_session / none

    %% 2. BE kiểm tra last session
    alt Có session và last_active < 1 phút
        BE-->>FE: Có session cũ.<br/>Hỏi user có muốn tiếp tục?
        FE->>FE: Hiển thị popup "Tiếp tục session cũ?"

        %% User lựa chọn
        alt User chọn "Tiếp tục"
            FE->>BE: Resume session (session_id)
            BE->>DB: Update last_active
            DB-->>BE: OK
            BE-->>FE: Trả về session_id + status=resumed + history
        else User chọn "Bắt đầu mới"
            FE->>BE: Create new session
            BE->>DB: Insert session mới
            DB-->>BE: new_session_id
            BE-->>FE: Trả về session_id + status=new
        end

    else Không có session hoặc > 1 phút
        BE->>DB: Insert session mới
        DB-->>BE: new_session_id
        BE-->>FE: Trả về session_id + status=new
    end

    %% Sau khi có session ID
    Note over FE: FE bắt đầu kết nối WebSocket

    %% 3. FE mở WebSocket
    FE->>BE: WebSocket Connect (/ws?session_id=xxx)
    BE->>Cache: Update session.last_active<br/>WebSocket=connected
    Cache-->>BE: OK
    BE-->>FE: WebSocket Ready

    Note over FE,BE: Session sẵn sàng để hội thoại với AI

```

### 3.3.3. Flow trao đổi

```mermaid
sequenceDiagram
    autonumber
    
    participant FE as Frontend (WebSocket)
    participant BE as Backend (FastAPI)
    participant STT as Triton STT (gRPC)
    participant MA as Triton Multi-Agent (gRPC)
    participant MQ as Redis
    participant WK as Worker Service
    participant PG as PostgreSQL
    participant S3 as MinIO Storage

    %% --- 1. User speaks ---
    FE->>BE: WebSocket Send(User's Audio Chunk)

    %% --- 2. BE calls STT ---
    BE->>STT: gRPC STT(audio)
    STT-->>BE: STT Text Result
    
    %% --- 3.1. BE send user's text to FE ---
    BE-->>FE: WebSocket Send(User's text)

    %% --- 3.2. BE sends text + history to Multi-Agent ---
    BE->>MA: gRPC Multi-Agent(text, chat history)
    
    %% --- 4. MA streams audio chunks back ---
    loop Streamed AI Response
        MA-->>BE: AI Audio Chunk + AI Text Segment
        BE->>FE: WebSocket Send(AI Audio Chunk + AI Text)
    end
    
    MA-->>BE: answer suggestion 
    BE-->>FE: WebSocket Send(suggestion)

    %% --- 5. Push both user/AI data to MQ ---
    BE->>MQ: Publish(user_audio, user_text, ai_audio, ai_text)

    %% --- 6. Worker consumes message ---
    MQ-->>WK: Deliver Message

    %% --- 7. Worker scoring system ---
    WK->>WK: Score & Feedback Generation

    %% --- 8. Worker saves structured data ---
    WK->>PG: Insert(text, score, metadata)
    
    %% --- 9. Worker saves raw audio ---
    WK->>S3: Upload(user_audio, ai_audio)

    PG-->>WK: Write OK
    S3-->>WK: Upload OK

```

# 4. Database

```mermaid
classDiagram
direction LR

class BareBaseModel {
    <<abstract>>
    +id : Integer
    +created_at : DateTime
    +updated_at : DateTime
}

class Auth {
    +email : String
    +hash_pass : String
}

class User {
    +auth_id : Integer FK
    +fullname : String
    +job : String
    +age : Integer
    +level : String
    +goal : JSONB
}

class Scenario {
    +user_id : Integer FK
    +title : String
    +img_url : String
    +ai_role : String
    +user_role : String
    +extra_description : JSONB
    +expected_result : JSONB
}

class Session {
    +scenario_id : Integer FK
    +user_id : Integer FK
    +start_time : DateTime
    +end_time : DateTime
}

class Sentence {
    +session_id : Integer FK
    +ai_content : String
    +user_content : String
    +ai_audio_url : String
    +user_audio_url : String
    +pronunciation : JSONB
    +fluency : JSONB
    +accuracy : JSONB
    +lexical : JSONB
}

%% Inheritance
BareBaseModel <|-- Auth
BareBaseModel <|-- User
BareBaseModel <|-- Scenario
BareBaseModel <|-- Session
BareBaseModel <|-- Sentence

%% Relations based on SQLAlchemy code
Auth "1" -- "1" User : auth
User "1" -- "many" Scenario : created_scenarios
User "1" -- "many" Session : sessions
Scenario "1" -- "many" Session : sessions
Session "1" -- "many" Sentence : sentences

```