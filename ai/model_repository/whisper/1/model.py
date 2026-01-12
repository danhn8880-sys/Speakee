import numpy as np
import triton_python_backend_utils as pb_utils
import torch
import os

class TritonPythonModel:
    def initialize(self, args):
        """
        `initialize` is called only once when the model is being loaded.
        """
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Load Whisper model
        from transformers import WhisperForConditionalGeneration
        model_id = os.getenv("WHISPER_MODEL_ID", "openai/whisper-small.en")
        
        print(f"Loading Whisper model: {model_id} on {self.device}")
        self.model = WhisperForConditionalGeneration.from_pretrained(model_id)
        self.model.to(self.device)
        self.model.eval()
        
        # Override generation config to disable forced tokens
        # This is crucial for whisper-small.en to generate full transcriptions
        self.model.generation_config.forced_decoder_ids = None
        self.model.generation_config.suppress_tokens = []
        
        print(f"Whisper model initialized successfully on {self.device}")

    def execute(self, requests):
        """
        `execute` is called for every request.
        """
        responses = []
        for request in requests:
            try:
                # Get input tensor
                input_features_tensor = pb_utils.get_input_tensor_by_name(request, "input_features")
                input_features = input_features_tensor.as_numpy()
                
                # Convert to torch tensor
                input_features_torch = torch.from_numpy(input_features).to(self.device)
                
                # Add batch dimension if needed
                if input_features_torch.dim() == 2:
                    input_features_torch = input_features_torch.unsqueeze(0)
                
                # Create attention mask (all ones since we don't have padding)
                attention_mask = torch.ones(
                    input_features_torch.shape[:2], 
                    dtype=torch.long, 
                    device=self.device
                )
                
                print(f"[DEBUG] Input features shape: {input_features_torch.shape}")
                print(f"[DEBUG] Attention mask shape: {attention_mask.shape}")
                print(f"[DEBUG] Generation config - forced_decoder_ids: {self.model.generation_config.forced_decoder_ids}")
                print(f"[DEBUG] Generation config - suppress_tokens: {self.model.generation_config.suppress_tokens}")
                
                # For English-only model, we need to set decoder_input_ids to force transcription
                # <|startoftranscript|> (50257) + <|en|> (50259) + <|transcribe|> (50359) + <|notimestamps|> (50363)
                decoder_input_ids = torch.tensor([[50257, 50259, 50359, 50363]], device=self.device)
                
                # Generate predictions
                # Generation config already set in initialize() to disable forced tokens
                with torch.no_grad():
                    predicted_ids = self.model.generate(
                        input_features_torch,
                        attention_mask=attention_mask,
                        decoder_input_ids=decoder_input_ids,
                        max_new_tokens=224,  # Reduced to fit within max_target_positions (448)
                        num_beams=5,
                        return_timestamps=False  # Disable timestamp generation
                        # Note: language and task params removed - using decoder_input_ids instead
                    )
                
                print(f"[DEBUG] Generated IDs shape: {predicted_ids.shape}")
                print(f"[DEBUG] Generated IDs: {predicted_ids}")
                
                # Convert to numpy
                predicted_ids_numpy = predicted_ids.cpu().numpy().astype(np.int32)
                
                # Remove batch dimension for output
                if predicted_ids_numpy.shape[0] == 1:
                    predicted_ids_numpy = predicted_ids_numpy[0]
                
                # Create output tensor
                output_tensor = pb_utils.Tensor("predicted_ids", predicted_ids_numpy)
                
                # Create response
                inference_response = pb_utils.InferenceResponse(output_tensors=[output_tensor])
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
        """
        `finalize` is called when the model is being unloaded.
        """
        print("Cleaning up Whisper model...")
        del self.model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
