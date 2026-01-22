import numpy as np
import triton_python_backend_utils as pb_utils
import torch
import os
import time
from transformers import WhisperForConditionalGeneration, WhisperTokenizer, WhisperFeatureExtractor


class TritonPythonModel:
    def initialize(self, args):
        """Initialize Whisper model and tokenizer"""
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        model_name = os.getenv("WHISPER_MODEL_ID", "")
        print(f"Loading Whisper model: {model_name}")
        
        self.model = WhisperForConditionalGeneration.from_pretrained(
            model_name, 
            torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
            use_safetensors=True
        ).to(self.device)
        
        # Optimization: Use BetterTransformer if available (PyTorch 2.0+)
        try:
            self.model = self.model.to_bettertransformer()
            print("Optimized Whisper model with BetterTransformer")
        except:
            pass

        self.tokenizer = WhisperTokenizer.from_pretrained(model_name)
        self.feature_extractor = WhisperFeatureExtractor.from_pretrained(model_name)
        
        print(f"Whisper model loaded on {self.device}")
        print(f"Vocab size: {self.tokenizer.vocab_size}")

    def execute(self, requests):
        """Execute inference and decode to text"""
        responses = []
        
        for request in requests:
            try:
                total_start = time.time()
                
                # Get raw audio input
                input_tensor = pb_utils.get_input_tensor_by_name(request, "audio_data")
                audio_data = input_tensor.as_numpy().squeeze()
                
                # Preprocess with feature extractor
                preprocess_start = time.time()
                # Note: WhisperFeatureExtractor expects raw audio at 16000Hz
                inputs = self.feature_extractor(audio_data, sampling_rate=16000, return_tensors="pt")
                input_features = inputs.input_features
                
                # Move to device and cast
                input_features_torch = input_features.to(self.device, dtype=self.model.dtype)
                print(f"⏱️ [DEBUG] Whisper preprocessing (feature extraction): {time.time() - preprocess_start:.4f}s")
                
                # Generate token IDs
                generate_start = time.time()
                with torch.no_grad():
                    predicted_ids = self.model.generate(input_features_torch)
                print(f"⏱️ [DEBUG] Whisper model.generate: {time.time() - generate_start:.4f}s")
                
                # Decode to text
                decode_start = time.time()
                transcription = self.tokenizer.batch_decode(
                    predicted_ids,
                    skip_special_tokens=True
                )[0]
                
                # Clean up text
                transcription = transcription.strip()
                print(f"⏱️ [DEBUG] Whisper decode: {time.time() - decode_start:.4f}s")
                
                print(f"Whisper transcription: '{transcription}'")
                print(f"⏱️ [DEBUG] Whisper total inference time: {time.time() - total_start:.4f}s")
                
                # Create output tensor (text as bytes)
                text_bytes = transcription.encode('utf-8')
                text_array = np.array([text_bytes], dtype=np.object_)
                
                output_tensor = pb_utils.Tensor("TEXT", text_array)
                
                inference_response = pb_utils.InferenceResponse(
                    output_tensors=[output_tensor]
                )
                responses.append(inference_response)
                
            except Exception as e:
                print(f"Error during Whisper inference: {e}")
                import traceback
                traceback.print_exc()
                
                error_response = pb_utils.InferenceResponse(
                    output_tensors=[],
                    error=pb_utils.TritonError(f"Whisper inference failed: {str(e)}")
                )
                responses.append(error_response)
        
        return responses

    def finalize(self):
        """Cleanup"""
        print("Cleaning up Whisper model...")
        del self.model
        del self.tokenizer
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
