# Giới thiệu Dự án Speakee

Speakee là một nền tảng học tiếng Anh thông minh ứng dụng trí tuệ nhân tạo (AI), được thiết kế để giúp người dùng vượt qua rào cản ngôn ngữ và cải thiện kỹ năng giao tiếp một cách tự nhiên nhất. Với sự kết hợp giữa công nghệ nhận dạng giọng nói tiên tiến và các mô hình ngôn ngữ lớn (LLM), Speakee mang đến một người bạn đồng hành luyện nói mọi lúc, mọi nơi.

---

## ✨ Tính năng nổi bật

### 🎙️ 01. AI Speech Recognition (Nhận dạng giọng nói)
- **Real-time Interface**: Hiển thị giao diện tương tác theo thời gian thực, phản hồi ngay lập tức khi người dùng nói.
- **Speech-to-Text (STT)**: Chuyển đổi giọng nói thành văn bản với độ chính xác cao, hỗ trợ phân tích sâu từng từ.
- **Phân tích đối chiếu**: So sánh phát âm của người dùng với mẫu chuẩn để chỉ ra sự khác biệt.

### 🤖 02. Instant AI Feedback (Phản hồi tức thì)
- **Pronunciation & Fluency**: Đánh giá chi tiết điểm phát âm và độ trôi chảy trong từng câu nói.
- **Grammar Correction**: Phát hiện các lỗi ngữ pháp và gợi ý cách diễn đạt tự nhiên hơn.
- **Gợi ý thông minh**: Cung cấp các câu trả lời mẫu hoặc cách đặt câu tốt hơn dựa trên ngữ cảnh hội thoại.

### 📱 03. Trải nghiệm PWA (Progressive Web App)
- **Cài đặt như App Native**: Có thể cài đặt trực tiếp lên màn hình chính điện thoại mà không cần qua App Store/Play Store.
- **Hỗ trợ Offline**: Cho phép truy cập một số tính năng và nội dung ngay cả khi không có kết nối mạng.
- **Mượt mà & Tối giản**: Giao diện fullscreen, không thanh địa chỉ, mang lại cảm giác chuyên nghiệp như ứng dụng di động thực thụ.

### 🔥 04. Duy trì thói quen (Gamification)
- **Hệ thống Streak**: Theo dõi số ngày học liên tục để khuyến khích tinh thần kiên trì.
- **Kịch bản thực tế (Scenarios)**: Luyện tập thông qua các tình huống giả lập đa dạng từ công việc đến đời sống.

---

## 🛠️ Công nghệ sử dụng

### 🌐 Front-End
- **React 19 & TypeScript**: Xây dựng giao diện hiện đại, đảm bảo tính an toàn về kiểu dữ liệu.
- **Tailwind CSS**: Framework CSS tiện lợi giúp giao diện responsive tối ưu trên mọi thiết bị.
- **Vite**: Công cụ build siêu nhanh, tối ưu hóa hiệu suất load trang.
- **PWA (vite-plugin-pwa)**: Biến website thành ứng dụng web tiến bộ với Service Workers và Manifest.

### ⚙️ Back-End
- **FastAPI (Python)**: Framework hiệu năng cao để xây dựng các API xử lý logic và tích hợp AI.
- **Celery & Redis**: Xử lý các tác vụ chạy ngầm (background tasks) như xử lý âm thanh, phân tích dữ liệu lớn.
- **JWT Authentication**: Đảm bảo bảo mật tài khoản người dùng và xác thực an toàn.

### 🗄️ Database & Infrastructure
- **PostgreSQL**: Hệ quản trị cơ sở dữ liệu quan hệ mạnh mẽ, lưu trữ thông tin người dùng và lộ trình học.
- **MinIO**: Hệ thống lưu trữ đối tượng (Object Storage) cho các tệp âm thanh và dữ liệu tĩnh.
- **Docker & Docker Compose**: Đóng gói ứng dụng, giúp việc triển khai (deploy) đồng nhất trên mọi môi trường.

### 🧠 AI & Model Serving
- **Triton Inference Server**: Nền tảng chuyên dụng từ NVIDIA để phục vụ các mô hình AI (STT, TTS) với độ trễ thấp.
- **Large Language Models (LLM)**: Tích hợp linh hoạt các mô hình như **BK LLM** (nội bộ) và **Gemini AI** để xử lý phản hồi thông minh.
