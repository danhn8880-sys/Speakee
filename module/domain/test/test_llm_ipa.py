import asyncio
import json
from module.domain.helper.transcript_to_ipa import get_ipa_from_llm


async def test_ipa():
    # 1. Các kịch bản test
    test_cases = [
        # "Please, repeate after me slowly and clearly"
        # "bird"
        # "Wow, that's was such a heartfelt answer. You really expressed yourself beautifully, that is real communication is all about"
        "Look, the thin beige fox should jump over the water each day, showing how he's foiled my plan and answered the bird beautifully in the garden."
        # "I go to school yesterday"
        # "Hello world",
        # "Pronunciation assessment is important",
        # "The quick brown fox jumps over the lazy dog",
    ]

    print("=== ĐANG TEST HÀM get_ipa_from_llm ===\n")

    for text in test_cases:
        print(f"Input text: '{text}'")
        try:
            # 2. Gọi hàm cần test
            # Lưu ý: Hàm này có thể yêu cầu biến môi trường cho API Key (OpenAI, Gemini, v.v.)
            result = await get_ipa_from_llm(text)

            # 3. Hiển thị kết quả
            if result:
                print("Kết quả IPA nhận được:")
                print(json.dumps(result, indent=4, ensure_ascii=False))
            else:
                print("Lỗi: Hàm trả về kết quả rỗng (None hoặc {}).")

        except Exception as e:
            print(f"Đã xảy ra lỗi khi gọi LLM: {e}")

        print("-" * 30)


if __name__ == "__main__":
    asyncio.run(test_ipa())
