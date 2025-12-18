from module.domain.agent.grammar_checker import GrammarChecker
import asyncio



if __name__ == "__main__":
    
    # Dữ liệu hội thoại giả lập của người dùng
    conversation_history = [
        "hi, my name is david.",
        "sahra is going to the market.",
        "i am tired."
    ]
     
    async def main_test():
        checker = GrammarChecker()
        
        print(f"Đang kiểm tra {len(conversation_history)} dòng...")
        
        # Gọi hàm check
        response = await checker.check_grammar(conversation_history)
        
        # In kết quả
        if not response.errors:
            print("Không có lỗi!")
        else:
            print(f"Tìm thấy {len(response.errors)} lỗi:")
            for i, error in enumerate(response.errors, 1):
                print("---")
                print(f"Error #{i}:")
                print(f"  Original: {error.error_sentence}")
                print(f"  Corrected: {error.correction}")
                print(f"  Explanation: {error.explanation}")

    asyncio.run(main_test())