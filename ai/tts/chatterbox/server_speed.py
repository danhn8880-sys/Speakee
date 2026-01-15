import os, re, time, torch, torchaudio
import sys

sys.path.insert(0, os.path.dirname(__file__))
from src.chatterbox import ChatterboxTTS

# --- Cấu hình tuỳ chọn ---
OUTPUT_DIR = "audio/chatterbox_long"
PREFIX = "long_pa"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# --------------------------

os.makedirs(OUTPUT_DIR, exist_ok=True)


def get_next_index(directory: str, prefix: str) -> int:
    """Tự động tìm index kế tiếp trong thư mục output"""
    files = os.listdir(directory)
    pattern = re.compile(rf"{prefix}_(\d+)\.")
    indices = [int(m.group(1)) for f in files if (m := pattern.search(f))]
    return max(indices, default=0) + 1


# --- Load model ---
print(f"🔹 Loading Chatterbox model on {DEVICE}...")
load_start = time.time()
model = ChatterboxTTS.from_pretrained(device=DEVICE)
print(f"✅ Model loaded in {time.time() - load_start:.2f}s")

# --- Warm-up model ---
print("🔥 Warming up model (ignore this run time)...")
_ = model.generate("Warm-up test sentence.", exaggeration=0.5, cfg_weight=0.5)
torch.cuda.synchronize() if DEVICE == "cuda" else None
print("✅ Warm-up complete!\n")

# --- Danh sách câu để test ---
texts = [
    # "You did really well today! I can see that you’re trying to improve your pronunciation, and it’s definitely paying off. Keep practicing every day, even if it’s just for a few minutes — small progress adds up quickly.",  # friendly
    # "When you speak, try to slow down a little. Focus on clarity instead of speed. It’s completely fine to take your time — fluency will come naturally with confidence.",  # calm
    # "I know it can be frustrating when you make the same mistake over and over again. But remember, every mistake is a sign that you’re learning something new. Don’t give up, okay?",  # encouraging
    # "That was excellent! You used the correct tense and sounded very natural. I’m so proud of you! Let’s keep this energy for the next part.",  # happy
    # "In today’s conversation, we practiced giving opinions and agreeing politely. Try to notice how your tone changes when you agree or disagree with someone — it’s an important part of sounding natural in English.",  # neutral
    # "Sometimes we all have days when speaking feels difficult. But even then, showing up and trying your best is what really matters. You’re doing better than you think.",  # sad
    # "You’re improving fast, and I can clearly hear your effort in every answer. Keep your confidence high, because English fluency isn’t about being perfect — it’s about communicating clearly and naturally.",  # motivating
    # "When you answer a question, start with a short response and then explain your idea in more detail. This helps you sound more fluent and confident during a conversation.",  # teacherly
    # "Wow, that was such a heartfelt answer. You really expressed yourself beautifully — that’s what real communication is all about.",  # emotional
    # "Let’s take a moment to think about your progress. Do you remember how you sounded when we first started? You’ve come such a long way since then, and that’s something to be proud of."
    "Look, the thin beige fox should jump over the water each day, showing how he's foiled my plan and answered the bird beautifully in the garden."
]

# --- Benchmark ---
total_time = 0
for text in texts:
    idx = get_next_index(OUTPUT_DIR, PREFIX)
    print(f"\n🗣️ Generating {PREFIX}_{idx}: {text}")

    start = time.time()
    with torch.no_grad():
        wav = model.generate(
            text,
            audio_prompt_path=None,  # clone từ voice mẫu (tùy chọn)
            exaggeration=0.5,  # mức độ biểu cảm (emotion intensity)
            cfg_weight=0.5,  # mức độ giữ giọng reference (guidance strength)
        )
    torch.cuda.synchronize() if DEVICE == "cuda" else None
    elapsed = time.time() - start
    total_time += elapsed

    # chuẩn hóa âm lượng
    wav = wav / wav.abs().max() * 0.9
    wav_path = f"{OUTPUT_DIR}/{PREFIX}_{idx}.wav"
    torchaudio.save(wav_path, wav.cpu(), model.sr, format="wav")

    print(f"✅ Saved {wav_path} in {elapsed:.2f}s")

# --- Thống kê kết quả ---
avg_time = total_time / len(texts)
chars = sum(len(t) for t in texts)
speed = chars / total_time
print("\n🎯 Done!")
print(f"📊 Average time per sentence: {avg_time:.2f}s")
print(f"⚡ Average speed: {speed:.2f} chars/sec")
