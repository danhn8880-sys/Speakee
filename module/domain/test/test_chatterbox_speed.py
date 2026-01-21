import tritonclient.grpc as grpcclient
import numpy as np
import wave
import os

def test_chatterbox_speed():
    # --- Cấu hình ---
    url = "localhost:8001"  # Thử đổi sang 8001 nếu 8004 không chạy
    model_name = "tts_chatterbox"
    
    test_cases = [
        "To start, could you tell me a bit about yourself and what interests you about this Customer Support role at our company?",
        "Communication is the key to success."
    ]
    
    output_dir = "module/domain/test/output/speed_test"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    print(f"Connecting to Triton at {url}...")
    try:
        # Tăng thời hạn timeout để tránh lỗi khi model load chậm
        triton_client = grpcclient.InferenceServerClient(url=url)
    except Exception as e:
        print(f"Failed to create client: {e}")
        return

    print(f"{'Text Content':<40} | {'Duration (s)':<12} | {'Status'}")
    print("-" * 70)

    for i, text in enumerate(test_cases):
        text_input = np.array([[text.encode("utf-8")]], dtype=np.object_)
        mode_input = np.array([[b"word"]], dtype=np.object_) # Giả định mode word như file (1)

        inputs = [
            grpcclient.InferInput("TEXT", text_input.shape, "BYTES"),
            grpcclient.InferInput("MODE", mode_input.shape, "BYTES"),
        ]
        
        inputs[0].set_data_from_numpy(text_input)
        inputs[1].set_data_from_numpy(mode_input)

        outputs = [grpcclient.InferRequestedOutput("AUDIO")]

        try:
            response = triton_client.infer(model_name=model_name, inputs=inputs)
            audio_data = response.as_numpy("AUDIO")
            
            # Tính toán thời lượng
            audio_int16 = (audio_data * 32767).astype(np.int16)
            audio_to_write = audio_int16.squeeze()
            sample_rate = 24000
            duration = len(audio_to_write) / sample_rate
            
            output_file = os.path.join(output_dir, f"speed_test_{i}.wav")
            with wave.open(output_file, 'w') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(audio_to_write.tobytes())

            print(f"{text[:37]+'..':<40} | {duration:<12.2f} | Success")

        except Exception as e:
            print(f"Inference failed for '{text[:20]}...': {e}")

if __name__ == "__main__":
    test_chatterbox_speed()