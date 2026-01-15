import numpy as np
import triton_python_backend_utils as pb_utils
import torch
from transformers import WhisperForConditionalGeneration, WhisperTokenizer


class TritonPythonModel:
    def initialize(self, args):
        """Initialize Whisper model and tokenizer"""
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        model_name = "openai/whisper-base.en"
        print(f"Loading Whisper model: {model_name}")
        
        self.model = WhisperForConditionalGeneration.from_pretrained(model_name).to(self.device)
        self.tokenizer = WhisperTokenizer.from_pretrained(model_name)
        
        print(f"Whisper model loaded on {self.device}")
        print(f"Vocab size: {self.tokenizer.vocab_size}")

    def execute(self, requests):
        """Execute inference and decode to text"""
        responses = []
        
        for request in requests:
            try:
                # Get input features (mel spectrogram)
                input_tensor = pb_utils.get_input_tensor_by_name(request, "input_features")
                input_features = input_tensor.as_numpy()
                
                # Convert to torch tensor
                input_features_torch = torch.from_numpy(input_features).to(self.device)
                
                # Generate token IDs
                with torch.no_grad():
                    predicted_ids = self.model.generate(input_features_torch)
                
                # Decode to text
                transcription = self.tokenizer.batch_decode(
                    predicted_ids,
                    skip_special_tokens=True
                )[0]
                
                # Clean up text
                transcription = transcription.strip()
                
                print(f"Whisper transcription: '{transcription}'")
                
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
