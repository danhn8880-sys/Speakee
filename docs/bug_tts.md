# Walkthrough: Sửa lỗi tạo từ TTS Triton

## Ngữ cảnh
Khi tạo audio cho các từ đơn lẻ, mô hình TTS sử dụng câu nhắc "The word is, {word}!" để đảm bảo phát âm tự nhiên hơn. Tuy nhiên, logic trích xuất chỉ lấy từ `{word}` bị lỗi:
1.  **Vấn đề**: Từ cần lấy đôi khi bị dính liền với câu nhắc nếu khoảng lặng không đủ rõ (ví dụ: các từ ngắn như "hi").
2.  **Vấn đề**: Các phần âm nhẹ của từ đôi khi bị cắt mất do phát hiện khoảng lặng quá gắt.

## Các thay đổi
### 1. Cải thiện Logic Trích xuất Từ (`model.py`)
Tôi đã cài đặt một chiến lược trích xuất mạnh mẽ hơn:
-   **Chiến lược Max Gap**: Thay vì chỉ lấy đoạn cuối cùng, giờ đây chúng ta tìm `max_gap` (khoảng lặng dài nhất) trong âm thanh. Điều này xác định chính xác khoảng nghỉ giữa "The word is," và từ mục tiêu.
-   **Gộp ngược (Backward Merging)**: Các từ bị chia thành nhiều đoạn (do ngắt quãng trong từ) giờ được gộp ngược từ cuối lên cho đến khi gặp `max_gap`.
-   **Tách thích ứng (Adaptive Splitting)**: Nếu `librosa` không tìm thấy điểm tách ở mức mặc định `top_db=45` (ví dụ: "hi" bị dính với "is,"), chúng ta thử lại với mức nghiêm ngặt hơn `top_db=30`. Điều này tách thành công "is," khỏi "hi".

### 2. Test Xác minh (`module/domain/test/test_word_gen.py`)
Đã tạo script test để:
-   Kết nối đến server Triton qua gRPC.
-   Gửi danh sách các từ: `["available", "intelligent", "communication", "successfully", "world", "hi"]`.
-   Lưu audio kết quả vào `module/domain/test/output/words/`.

## Kết quả Xác minh
-   **"available", "intelligent", "communication", "successfully"**: Trích xuất chính xác bằng chiến lược Max Gap chuẩn.
-   **"hi"**: Ban đầu bị dính, giờ trích xuất chính xác nhờ thử lại với `top_db=30`.
-   **"world"**: Trích xuất chính xác.

Các file audio được tạo trong `module/domain/test/output/words/` xác nhận rằng chỉ có từ mục tiêu, không còn câu nhắc "The word is".

## Điều tra File lạ
File `ai/model_repository/to.wav` được tạo bởi `inferrence.py` do có một call `self.save(wav, "to.wav")` được hardcode trong phương thức `generate`. Dòng này đã được comment lại để giữ thư mục sạch sẽ.

## Test Module Phát âm
Tôi cũng đã tạo/xác minh khả năng tạo TTS cho các từ phát âm sai của module phát âm:
1.  **Sửa Code**: Sửa lỗi `TypeError` trong `pronunciation.py` do truyền dictionary thay vì list, đảm bảo logic đánh giá chạy mượt mà.
2.  **Script Test**: Tạo `module/domain/test/test_pronunciation.py`.
3.  **Kết quả**: Test đã giả lập thành công việc phát âm sai ("banana"), tạo TTS cho nó, và upload lên MinIO. URL trả về đã được xác minh.

## Sửa lỗi Phân biệt Hoa/Thường "Banana"
Chúng ta đã xác định rằng các từ được gửi đến mô hình TTS ở dạng **IN HOA** (ví dụ: "BANANA") dẫn đến kiểu trọng âm/phát âm sai so với đầu vào chữ thường.
-   **Sửa lỗi**: Cập nhật `module/domain/triton/pronunciation.py` để chuyển các từ phát âm sai thành chữ thường (`word_lower`) trước khi gửi đến phương thức `get_speech_from_word`.
-   **Xác minh**: Log xác nhận rằng "banana" (chữ thường) giờ được gửi đến TTS ngay cả khi danh sách từ sai sử dụng khóa in hoa.
