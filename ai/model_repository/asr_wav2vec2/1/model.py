import numpy as np
import triton_python_backend_utils as pb_utils
import torch
import os
import time

# Import IPA normalizer (in same directory)
from asr_ipa_normalizer import normalize_asr_ipa

class TritonPythonModel:
    def initialize(self, args):
        """
        `initialize` is called only once when the model is being loaded.
        """
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Load Wav2Vec2 model AND processor
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
        model_id = os.getenv("WAV2VEC2_MODEL_ID", "facebook/wav2vec2-lv-60-espeak-cv-ft")
        
        print(f"Loading Wav2Vec2 model: {model_id} on {self.device}")
        self.model = Wav2Vec2ForCTC.from_pretrained(model_id)
        self.model.to(self.device)
        self.model.eval()
        
        # Load processor for decoding
        print(f"Loading Wav2Vec2 processor for decoding...")
        self.processor = Wav2Vec2Processor.from_pretrained(model_id)
        
        self.vocab_size = self.model.config.vocab_size
        
        print(f"✓ Wav2Vec2 model initialized on {self.device}")
        print(f"✓ Vocab size: {self.vocab_size}")
        print(f"✓ IPA normalization enabled")

    def execute(self, requests):
        """
        `execute` is called for every request.
        Returns normalized IPA phonemes instead of raw logits.
        """
        responses = []
        for request in requests:
            try:
                total_start = time.time()
                
                # Get input tensor
                input_values_tensor = pb_utils.get_input_tensor_by_name(request, "input_values")
                input_values = input_values_tensor.as_numpy()
                
                # Convert to torch tensor
                input_values_torch = torch.from_numpy(input_values).to(self.device)
                
                # Ensure batch dimension exists
                if input_values_torch.dim() == 1:
                    input_values_torch = input_values_torch.unsqueeze(0)
                
                print(f"[DEBUG] Input shape: {input_values_torch.shape}")
                
                # Run inference
                inference_start = time.time()
                with torch.no_grad():
                    logits = self.model(input_values_torch).logits
                print(f"⏱️ [DEBUG] ASR model inference: {time.time() - inference_start:.4f}s")
                
                print(f"[DEBUG] Logits shape: {logits.shape}")
                
                # Decode logits → phonemes (eSpeak IPA)
                decode_start = time.time()
                predicted_ids = torch.argmax(logits, dim=-1)
                transcription = self.processor.batch_decode(predicted_ids)[0]
                print(f"⏱️ [DEBUG] ASR decode: {time.time() - decode_start:.4f}s")
                
                # Split into phoneme list
                phonemes_raw = [p.strip() for p in transcription.split() if p.strip()]
                print(f"[DEBUG] Raw phonemes (eSpeak): {phonemes_raw}")
                
                # === NEW: Normalize IPA ===
                normalize_start = time.time()
                phonemes_normalized = normalize_asr_ipa(phonemes_raw)
                print(f"⏱️ [DEBUG] IPA normalize: {time.time() - normalize_start:.4f}s")
                print(f"[DEBUG] Normalized phonemes (Standard): {phonemes_normalized}")
                print(f"⏱️ [DEBUG] ASR total time: {time.time() - total_start:.4f}s")
                
                # Convert to space-separated string
                phonemes_str = " ".join(phonemes_normalized)
                
                # Create output tensor (string)
                # Note: Triton expects bytes/string output as object dtype numpy array
                output_data = np.array([phonemes_str], dtype=object)
                output_tensor = pb_utils.Tensor("phonemes", output_data)
                
                # Create response
                inference_response = pb_utils.InferenceResponse(output_tensors=[output_tensor])
                responses.append(inference_response)
                
            except Exception as e:
                print(f"Error during ASR inference: {e}")
                import traceback
                traceback.print_exc()
                error_response = pb_utils.InferenceResponse(
                    output_tensors=[],
                    error=pb_utils.TritonError(f"ASR inference failed: {str(e)}")
                )
                responses.append(error_response)

        return responses

    def finalize(self):
        """
        `finalize` is called when the model is being unloaded.
        """
        print("Cleaning up Wav2Vec2 model...")
        del self.model
        del self.processor
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
