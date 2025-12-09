from module.domain.historymanager.summarizer import Summarizer
from loguru import logger

class ChatHistoryManager:
    def __init__(self,
        summarizer: Summarizer,
        tokenizer: None,
        system_prompt: str = None, 
        max_recent_tokens: int = 1500,
        summarization_chunk_tokens: int = 1000, # Mục tiêu tóm tắt
        max_summary_input_tokens: int = 1024
    ):
        self.system_prompt_message = None
        if system_prompt:
            self.system_prompt_message = {"role": "system", "content": system_prompt}
        
        self.conversation_summary_message = None
        self.conversation_history = [] 
        
        self.max_recent_tokens = max_recent_tokens
        self.summarization_chunk_tokens = min(summarization_chunk_tokens, max_summary_input_tokens)
        self.max_summary_input_tokens = max_summary_input_tokens
            
        self.summarizer = summarizer
        self.tokenizer = tokenizer 
        
        if not self.summarizer or not self.tokenizer:
            print("CẢNH BÁO: Thiếu Summarizer hoặc Tokenizer. Tóm tắt sẽ bị vô hiệu hóa.")
            self.summarizer = None

    def add_turn(self, assistant_content: str, user_content: str):
        self.conversation_history.append({"role": "assistant", "content": assistant_content})
        self.conversation_history.append({"role": "user", "content": user_content})
        self._manage_history()

    # --- CÁC HÀM TRỢ GIÚP ĐẾM TOKEN ---
    def get_text_tokens(self, text: str) -> int:
        if not text:
            return 0
        return len(self.tokenizer.encode(text, max_length=4096, truncation=True))

    def get_message_tokens(self, message: dict) -> int:
        # Đếm token cho nội dung
        return self.get_text_tokens(message.get('content', ''))

    def get_formatted_message_tokens(self, msg: dict):
        # Đếm token cho chuỗi đã định dạng (VD: "user: Hello\n")
        msg_str = f"{msg['role']}: {msg.get('content', '')}\n"
        return msg_str, self.get_text_tokens(msg_str)

    def get_recent_message_tokens(self, message_list=None) -> int:
        """Đếm tổng số token trong một danh sách tin nhắn."""
        if message_list is None:
            message_list = self.conversation_history
        return sum(self.get_message_tokens(msg) for msg in message_list)

    def summarize_chunk(self, text_to_summarize: str):
        logger.info(f"\n[ChatManager]: Yêu cầu tóm tắt {len(text_to_summarize)} ký tự...")
        
        try:
            summary_dict = self.summarizer.get_summary(text_to_summarize)
            new_summary = summary_dict.get('summary_text')
            
            print(f"[ChatManager]: ... Tóm tắt nhận được: '{new_summary}' ...")
            return new_summary
        except Exception as e:
            logger.error(f"Lỗi khi gọi self.summarizer.get_summary: {e}", exc_info=True)
            return None

    def _manage_history(self):
        if not self.summarizer:
            return

        current_tokens = self.get_recent_message_tokens()
        if current_tokens <= self.max_recent_tokens:
            return # Vẫn trong giới hạn

        logger.info(f"\n--- (Lịch sử gần đây đạt {current_tokens} tokens (ngưỡng {self.max_recent_tokens}).")
        
        # 1. TÍNH TOÁN NGÂN SÁCH (TOKEN BUDGETING)
        safety_margin = 24 
        hard_limit = self.max_summary_input_tokens - safety_margin

        # Kiểm tra xem self.conversation_summary_message có tồn tại không TRƯỚC KHI gọi .get()
        old_summary = self.conversation_summary_message.get('content', '') if self.conversation_summary_message else ""
        
        text_header = ""
        if old_summary:
            text_header += f"\nBối cảnh trước đó: {old_summary}"
        else:
            text_header += "\nBối cảnh trước đó: Không có"
        text_header += "\n\nCuộc hội thoại mới:\n"
        
        header_tokens = self.get_text_tokens(text_header)
        
        available_tokens_for_new_messages = hard_limit - header_tokens

        if available_tokens_for_new_messages <= 0:
            logger.error("Tóm tắt cũ quá dài... Cắt tỉa...")
            self.conversation_summary_message = None
            self._manage_history() 
            return

        # 2. XÁC ĐỊNH CHUNK CẦN TÓM TẮT
        tokens_to_remove = current_tokens - self.max_recent_tokens
        target_tokens_to_grab = max(tokens_to_remove, self.summarization_chunk_tokens)
        tokens_to_grab = min(target_tokens_to_grab, available_tokens_for_new_messages)
        
        logger.info(f"---  Ngân sách: Tối đa {hard_limit}, Header {header_tokens}, Còn lại {available_tokens_for_new_messages}")
        logger.info(f"---  Mục tiêu: Lấy {tokens_to_grab} tokens (dựa trên nội dung) để tóm tắt...")

        tokens_in_chunk = 0
        split_index = 0
        messages_content_to_summarize = [] 

        for i, msg in enumerate(self.conversation_history):
            msg_str, msg_tokens = self.get_formatted_message_tokens(msg)

            if tokens_in_chunk + msg_tokens > available_tokens_for_new_messages:
                split_index = i if i % 2 == 0 else i - 1
                break
                
            messages_content_to_summarize.append(msg_str)
            tokens_in_chunk += msg_tokens # Đếm token *đã định dạng*
            split_index = i + 1 

            # Đếm token *nội dung* để so sánh với mục tiêu
            # (Chúng ta dùng token nội dung thô để quyết định khi nào dừng)
            content_tokens_in_chunk = self.get_recent_message_tokens(self.conversation_history[:split_index])
            
            # i lẻ (index 1, 3, 5...) là tin nhắn 'user', kết thúc 1 lượt
            if content_tokens_in_chunk >= tokens_to_grab and i % 2 != 0:
                break
        else:
            # Xử lý Vòng lặp kết thúc (edge case)
            if len(self.conversation_history) <= 2:
                logger.warning("Lịch sử quá token nhưng không thể tóm tắt. Cắt bỏ 2 tin nhắn đầu...")
                self.conversation_history = self.conversation_history[2:]
                return
            
            split_index = len(self.conversation_history) - 2 
            if split_index % 2 != 0:
                split_index -= 1
            
            # Build lại nội dung tóm tắt cho trường hợp này
            messages_content_to_summarize = []
            tokens_in_chunk = 0
            for msg in self.conversation_history[:split_index]:
                msg_str, msg_tokens = self.get_formatted_message_tokens(msg)
                messages_content_to_summarize.append(msg_str)
                tokens_in_chunk += msg_tokens

        if split_index == 0 or not messages_content_to_summarize:
            logger.warning("Không thể tóm tắt (chunk quá lớn?). Cắt 2 tin nhắn đầu...")
            self.conversation_history = self.conversation_history[2:]
            return
            
        messages_to_keep = self.conversation_history[split_index:]
        
        # 3. GỌI TÓM TẮT VÀ CẬP NHẬT
        logger.info(f"--- Tóm tắt {split_index} tin nhắn ({tokens_in_chunk} tokens đã định dạng) ---")
        
        final_text_to_summarize = text_header + "".join(messages_content_to_summarize)
        print(f'Nội dung cần tóm tắt: {final_text_to_summarize}')
        
        new_summary_content = self.summarize_chunk(final_text_to_summarize)
        
        if new_summary_content:
            self.conversation_summary_message = {"role": "system", "content": new_summary_content}
            self.conversation_history = messages_to_keep
            new_total_tokens = self.get_recent_message_tokens()
            logger.info(f"--- (Tóm tắt hoàn tất. Lịch sử gần đây: {new_total_tokens} tokens) ---")
        else:
            logger.error("--- (Tóm tắt thất bại. Thực hiện cắt tỉa kiểu trượt) ---")
            self.conversation_history = messages_to_keep

    def get_history(self) -> list:
        full_history = []
        if self.system_prompt_message:
            full_history.append(self.system_prompt_message)
        if self.conversation_summary_message:
            full_history.append(self.conversation_summary_message)
        full_history.extend(self.conversation_history)
        return full_history

    def clear_history(self):
        self.conversation_history = []
        self.conversation_summary_message = None
        logger.info("--- (Lịch sử tóm tắt và tin nhắn gần đây đã được xóa) ---")

    def display_history(self):
        print("="*60)
        print("NỘI DUNG LỊCH SỬ HỘI THOẠI (QUẢN LÝ BẰNG TOKEN)")
        print("="*60)
        print("--- 1. SYSTEM PROMPT (ROLE) ---")
        if self.system_prompt_message:
            print(f"[{self.system_prompt_message['role'].upper()}] {self.system_prompt_message['content']}")
        else: 
            print("(Không có)")
        print("\n--- 2. CONVERSATION SUMMARY (TÍCH LŨY) ---")
        if self.conversation_summary_message:
            print(f"[{self.conversation_summary_message['role'].upper()}] {self.conversation_summary_message['content']}")
        else: 
            print("(Chưa có)")
        recent_tokens = self.get_recent_message_tokens()
        print(f"\n--- 3. RECENT MESSAGES (Cửa sổ: {recent_tokens}/{self.max_recent_tokens} tokens) ---")
        if not self.conversation_history:
             print("(Không có)")
        else:
            for msg in self.conversation_history:
                print(f"[{msg['role'].upper()}] {msg['content']}")
                print("-"*20)
        print("="*60)