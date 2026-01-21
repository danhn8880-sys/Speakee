import torchaudio
from inferrence import ChatterboxInference

def get_duration(filename):
    metadata = torchaudio.info(filename)
    return metadata.num_frames / metadata.sample_rate

# 1. Khởi tạo model
print("--- Đang load model... ---")
app = ChatterboxInference()
test_text = "Hello, welcome to Speakee. This is a test to compare the speaking rate."

# 2. Generate bản NHANH (Mặc định)
print("\n1. Đang tạo bản Gốc (cfg_weight=0.5)...")
wav_fast = app.generate(test_text, cfg_weight=0.5)
app.save(wav_fast, "test_fast.wav")
duration_fast = get_duration("test_fast.wav")

# 3. Generate bản CHẬM (Đã chỉnh)
print("\n2. Đang tạo bản Chậm (cfg_weight=0.1)...") # Thử hẳn 0.1 cho khác biệt rõ
wav_slow = app.generate(test_text, cfg_weight=0.1) 
app.save(wav_slow, "test_slow.wav")
duration_slow = get_duration("test_slow.wav")

# 4. So sánh kết quả
print("\n" + "="*30)
print(f"⏱️  Độ dài bản Gốc: {duration_fast:.4f} giây")
print(f"⏱️  Độ dài bản Chậm: {duration_slow:.4f} giây")
print("="*30)

diff = duration_slow - duration_fast
if diff > 0.1:
    print(f"✅ THÀNH CÔNG! Bản chậm dài hơn {diff:.2f} giây.")
    print("Model đã nói chậm hơn, bạn hãy mở 2 file test_fast.wav và test_slow.wav để nghe thử.")
else:
    print("❌ KHÔNG ĐỔI. Tham số cfg_weight không ảnh hưởng nhiều đến model này.")
    print("👉 Bạn nên quay lại giải pháp dùng thư viện librosa (Time Stretch).")