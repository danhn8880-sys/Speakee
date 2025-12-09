from transformers import AutoTokenizer
from module.domain.historymanager.history_manager import ChatHistoryManager
from module.domain.historymanager.summarizer import Summarizer
from loguru import logger
import time
import json


if __name__ == "__main__":
    print("Đang khởi tạo Summarizer (LangChainClient)...")
    
    summarizer = Summarizer()

    if not summarizer.llm_client:
        print("LỖI: Không thể khởi tạo llm_client trong Summarizer. Thoát.")
        exit()

    print("Đang tải tokenizer (để ChatHistoryManager đếm token)...")
    try:
        tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4")
    except Exception:
        print("Cảnh báo: Không tìm thấy tokenizer Qwen, dùng 'gpt2' làm fallback.")
        tokenizer = AutoTokenizer.from_pretrained("gpt2")
        
    system_prompt = "Bạn là một nhà tuyển dụng tài ba, luôn hỏi ứng viên những câu hỏi trọng tâm."
    
    chat_manager = ChatHistoryManager(
        summarizer=summarizer,
        tokenizer=tokenizer,
        system_prompt=system_prompt, 
        
        # Đặt giới hạn rất thấp (20) để Lượt 2 kích hoạt
        max_recent_tokens=20, # Nếu dùng theo app thì để 2500
        
        # Mục tiêu tóm tắt (vẫn giữ 40)
        summarization_chunk_tokens=40, # Nếu dùng theo app thì để 800
        
        # FIX 5 (Khuyến nghị): Cập nhật giới hạn token cho mô hình LangChain
        max_summary_input_tokens=4096
    )

    print("\n>>> Thêm Lượt 1 (Asst: Hi, what's your name? | User: My name is David.)")
    # Lượt 1: (Chỉ nội dung) ~11 tokens. Tổng: 11. (11 <= 20). OK.
    chat_manager.add_turn("Hi, what's your name?", "My name is David.")
    
    chat_manager.display_history()

    print("\n>>> Thêm Lượt 2 (Asst: How old are you? | User: I'm 19 years old.)")
    # Lượt 2: (Chỉ nội dung) ~10 tokens. 
    # Tổng: 11 + 10 = 21 tokens.
    # (21 > 20) -> KÍCH HOẠT TÓM TẮT!
    start_time = time.time()
    chat_manager.add_turn("How old are you?", "I'm 19 years old.")
    end_time = time.time()
    # Ghi chú: Thời gian này giờ bao gồm cả lượt gọi API LLM
    print(f"==> (Việc tóm tắt Lượt 1 [gọi LLM] mất {end_time - start_time:.2f} giây) <==")

    chat_manager.display_history()

    # Lượt 3 (Lịch sử giờ chỉ còn Lượt 2, ~10 tokens)
    print("\n>>> Thêm Lượt 3 (Asst: Which university? | User: I study at DUT.)")
    # Lượt 3: (Chỉ nội dung) ~12 tokens.
    # Tổng: 10 + 12 = 22 tokens.
    # (22 > 20) -> KÍCH HOẠT TÓM TẮT LẦN NỮA!
    start_time = time.time()
    chat_manager.add_turn("Which university do you study at?", "I study at DUT.")
    end_time = time.time()
    print(f"==> (Việc tóm tắt Lượt 2 [gọi LLM] mất {end_time - start_time:.2f} giây) <==")

    chat_manager.display_history()

    # --- Thêm Lượt 4 ---
    print("\n>>> Thêm Lượt 4 (Asst: What is your major? | User: I am studying Software Engineering.)")
    # Lượt 4: (Nội dung ~10 tokens)
    # (Giả sử Lượt 3 còn ~12 tokens). Tổng: 12 + 10 = 22 tokens.
    # (22 > 20) -> KÍCH HOẠT TÓM TẮT LẦN NỮA!
    start_time = time.time()
    chat_manager.add_turn("What is your major?", "I am studying Software Engineering.")
    end_time = time.time()
    print(f"==> (Việc tóm tắt Lượt 3 mất {end_time - start_time:.2f} giây) <==")

    chat_manager.display_history()

    # --- Thêm Lượt 5 ---
    print("\n>>> Thêm Lượt 5 (Asst: Do you have project experience? | User: Yes, I built a dictionary app with C++ and SFML.)")
    # Lượt 5: (Nội dung ~19 tokens)
    # (Giả sử Lượt 4 còn ~10 tokens). Tổng: 10 + 19 = 29 tokens.
    # (29 > 20) -> KÍCH HOẠT TÓM TẮT LẦN NỮA!
    start_time = time.time()
    chat_manager.add_turn("That's relevant. Do you have any project experience?", "Yes, I built a dictionary application using C++ and SFML.")
    end_time = time.time()
    print(f"==> (Việc tóm tắt Lượt 4 mất {end_time - start_time:.2f} giây) <==")

    chat_manager.display_history()

    # --- Thêm Lượt 6 ---
    print("\n>>> Thêm Lượt 6 (Asst: Why this company? | User: I am interested in your AI English tutor project.)")
    # Lượt 6: (Nội dung ~27 tokens)
    # (Giả sử Lượt 5 còn ~19 tokens). Tổng: 19 + 27 = 46 tokens.
    # (46 > 20) -> KÍCH HOẠT TÓM TẮT LẦN NỮA!
    start_time = time.time()
    chat_manager.add_turn("Why are you interested in this position at our company?", "I am very interested in the AI English Tutor application you are developing. I have experience with Python, Streamlit, and Whisper.")
    end_time = time.time()
    print(f"==> (Việc tóm tắt Lượt 5 mất {end_time - start_time:.2f} giây) <==")

    chat_manager.display_history()

    final_history_for_api = chat_manager.get_history()
    print("\n\n*** Lịch sử cuối cùng sẵn sàng gửi cho API (Cấu trúc 3 phần): ***")
    print(json.dumps(final_history_for_api, indent=2, ensure_ascii=False))