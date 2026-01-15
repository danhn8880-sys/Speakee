import asyncio
import numpy as np
import os
from module.domain.triton_client import TritonClient


async def main():
    # 1. Khởi tạo Client (đảm bảo Triton Server đang chạy tại localhost:8001 hoặc truyền URL vào)
    client = TritonClient(url="localhost:8001")

    # 2. Đường dẫn tới file audio mẫu (phải là file .wav, 16kHz thì tốt nhất)
    audio_path = (
        "/home/nguyenhuynh/Documents/ai-english/module/domain/test/fullaudio.wav"
        # "/home/nguyenhuynh/Documents/ai-english/module/domain/test/wrong.wav"
    )

    # print(f"Max amplitude: {np.max(np.abs(audio_path))}")

    if not os.path.exists(audio_path):
        print(f"Lỗi: Không tìm thấy file tại {audio_path}")
        return

    # 3. Đọc dữ liệu audio dưới dạng bytes
    with open(audio_path, "rb") as f:
        audio_bytes = f.read()

    print(f"Đang gửi audio ({len(audio_bytes)} bytes) tới server...")

    # 4. Gọi hàm cần test
    try:
        phonemes = await client.asr_audio_to_phonemes(audio_bytes)

        # 5. In kết quả
        print("\n--- KẾT QUẢ PHIÊN ÂM IPA ---")
        if phonemes:
            print("Phonemes nhận được:", " ".join(phonemes))
        else:
            print("Không nhận được phiên âm nào (List rỗng).")

    except Exception as e:
        print(f"Đã xảy ra lỗi khi gọi hàm: {e}")


if __name__ == "__main__":
    # Chạy vòng lặp sự kiện asyncio
    asyncio.run(main())
