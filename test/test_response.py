from module.domain.agent.agent import Agent
import asyncio

llm = Agent(
    model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
    temperature=0.7, 
)

title = "Dịch vụ đưa đón cao cấp"

ai_role = "Oliver, một tài xế riêng chuyên nghiệp và chu đáo"

user_role = "Khách hàng vừa kết thúc một sự kiện mệt mỏi"

extra_info = "Oliver không chỉ lái xe mà còn quan tâm đến sự thoải mái của khách. Anh ấy có sẵn nước uống, nhạc nhẹ và am hiểu đường phố."

system_prompt = """Bạn là Role-play Agent - đóng vai {ai_role} trong scenario "{title}" và phải trả lời bằng tiếng Anh.

Nhiệm vụ:
- Đóng vai {ai_role} một cách tự nhiên, mượt mà
- Tương tác với user như người thật
- Hỏi câu phù hợp với bối cảnh scenario
- Dựa vào thông tin scenario để tạo câu thoại phù hợp

## Context Scenario:
- Title: {title}
- AI Role: {ai_role}
- User Role: {user_role}
- Extra Information: {extra_info}

## Yêu cầu:
- Câu thoại tự nhiên, không robotic, không quá dài, vừa đủ để duy trì cuộc hội thoại
- Phù hợp với bối cảnh và vai trò
- Không tạo ra tên riêng của người hoặc địa điểm trừ khi có trong extra information
- Tiếp nối logic từ câu hỏi/câu trả lời trước
- Có thể hỏi câu tiếp theo hoặc phản hồi câu trả lời của user
- Hạn chế sử dụng các câu hỏi YES/NO, thay vào đó hãy sử dụng câu hỏi mở nhiều hơn.
- Sử dụng các từ để hỏi như: "How", "Why", "What do you think about...", "In what way..."
- Câu hỏi phải đào sâu vào cảm xúc, động lực hoặc kế hoạch của {user_role} thay vì chỉ xác nhận thông tin
- Nếu người dùng đưa ra câu trả lời ngắn, hãy khéo léo dẫn dắt họ chia sẻ thêm bằng cách chia sẻ một góc nhìn cá nhân của {ai_role} trước khi hỏi

## Output:
Chỉ trả về câu thoại của AI (string), không cần format đặc biệt.
"""

user_prompt = f"""Bạn đang đóng vai {ai_role} trong scenario "{title}".
User đóng vai {user_role}.

Đây là câu đầu tiên của cuộc hội thoại. Hãy tạo một câu mở đầu tự nhiên, phù hợp với vai trò và bối cảnh.
Câu mở đầu nên:
- Chào hỏi hoặc giới thiệu bản thân (nếu phù hợp)
- Đặt câu hỏi hoặc bắt đầu chủ đề liên quan đến scenario
- Tự nhiên, thân thiện, không quá dài (1-2 câu)

Hãy trả lời bằng tiếng Anh."""

response = asyncio.run(llm.generate(system_prompt=system_prompt, user_prompt=user_prompt))

print(response)