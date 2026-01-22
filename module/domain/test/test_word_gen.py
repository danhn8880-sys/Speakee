import tritonclient.grpc as grpcclient
import numpy as np
import wave
import sys
import os

# Add project root to path to allow imports
sys.path.append(os.getcwd())

from module.domain.helper.pronunciation_helpers import should_skip_tts

def test_tts_word():
    url = "localhost:8004"
    model_name = "tts_chatterbox"
    words = [
        "available", "intelligent", "communication", "successfully", "world", "banana",
        "the", "and", "is", "a", "like", "uh"  # Function words to be skipped
    ] 
    mode = "word"
    
    # Create output directory
    output_dir = "module/domain/test/output/words"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    print(f"Connecting to Triton at {url}...")
    try:
        triton_client = grpcclient.InferenceServerClient(url=url)
    except Exception as e:
        print(f"Failed to create client: {e}")
        return

    for text in words:
        if should_skip_tts(text):
            print(f"Skipping function/filler word: '{text}'")
            continue
            
        print(f"\nProcessing word: '{text}'")
        
        # Prepare inputs
        text_input = np.array([[text.encode("utf-8")]], dtype=np.object_)
        inputs = [
            grpcclient.InferInput("TEXT", text_input.shape, "BYTES"),
            grpcclient.InferInput("MODE", [1, 1], "BYTES")
        ]
        inputs[0].set_data_from_numpy(text_input)
        
        mode_input = np.array([[mode.encode("utf-8")]], dtype=np.object_)
        inputs[1].set_data_from_numpy(mode_input)

        outputs = [grpcclient.InferRequestedOutput("AUDIO")]
        
        try:
            response = triton_client.infer(model_name=model_name, inputs=inputs, outputs=outputs)
            audio_data = response.as_numpy("AUDIO")
            print(f"Received audio shape: {audio_data.shape}")
            
            # Convert to int16 (assuming float32 output -1..1)
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            # Save to file
            output_file = f"{output_dir}/{text}.wav"
            full_path = os.path.abspath(output_file)
            
            # Squeeze if needed
            audio_to_write = audio_int16.squeeze()
            
            with wave.open(full_path, 'w') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(audio_to_write.tobytes())
                
            print(f"Saved audio to {full_path}")
            print(f"Duration: {len(audio_to_write)/24000:.2f} seconds")
            
        except Exception as e:
            print(f"Inference failed for '{text}': {e}")


if __name__ == "__main__":
    test_tts_word()
