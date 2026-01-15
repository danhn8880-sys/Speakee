import numpy as np
import triton_python_backend_utils as pb_utils
import torch
import os
import sys

# Add the current directory to sys.path to find 'src' and 'inferrence'
current_dir = os.path.dirname(__file__)
if current_dir not in sys.path:
    sys.path.append(current_dir)

from inferrence import ChatterboxInference

class TritonPythonModel:
    def initialize(self, args):
        """
        `initialize` is called only once when the model is being loaded.
        """
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = ChatterboxInference()
        print(f"Chatterbox TTS model initialized on {self.device}")
        print("Supported modes: 'sentence' (default), 'word'")

    def execute(self, requests):
        """
        `execute` is called for every request.
        Supports two modes:
        - sentence (default): Generate full text audio
        - word: Add context and extract only the word
        """
        responses = []
        for request in requests:
            try:
                # Get TEXT input
                text_tensor = pb_utils.get_input_tensor_by_name(request, "TEXT")
                text_data = text_tensor.as_numpy()
                
                # Convert bytes to string
                if text_data.dtype.type is np.object_ or text_data.dtype.type is np.bytes_:
                    text_bytes = text_data[0][0] if text_data.ndim > 1 else text_data[0]
                    text = text_bytes.decode('utf-8') if hasattr(text_bytes, 'decode') else str(text_bytes)
                else:
                    text = str(text_data[0][0] if text_data.ndim > 1 else text_data[0])
                
                # Get MODE input (optional)
                mode_tensor = pb_utils.get_input_tensor_by_name(request, "MODE")
                if mode_tensor is not None:
                    mode_data = mode_tensor.as_numpy()
                    if mode_data.dtype.type is np.object_ or mode_data.dtype.type is np.bytes_:
                        mode_bytes = mode_data[0][0] if mode_data.ndim > 1 else mode_data[0]
                        mode = mode_bytes.decode('utf-8') if hasattr(mode_bytes, 'decode') else str(mode_bytes)
                    else:
                        mode = str(mode_data[0][0] if mode_data.ndim > 1 else mode_data[0])
                else:
                    mode = "sentence"  # Default mode
                
                print(f"[TTS] Mode: {mode}, Text: {text}")
                
                # Process based on mode
                if mode == "word":
                    # Word mode: Add context for better pronunciation
                    full_text = f"The word is, {text}!"
                    audio_tensor = self.model.generate(full_text)
                    audio_numpy = audio_tensor.cpu().numpy()
                    
                    # Extract only the word part (last segment)
                    audio_numpy = self._extract_word_audio(audio_numpy)
                else:
                    # Sentence mode: Generate as-is
                    audio_tensor = self.model.generate(text)
                    audio_numpy = audio_tensor.cpu().numpy()
                
                # Create output tensor
                output_tensor = pb_utils.Tensor("AUDIO", audio_numpy.astype(np.float32))
                
                # Create response
                inference_response = pb_utils.InferenceResponse(output_tensors=[output_tensor])
                responses.append(inference_response)
                
            except Exception as e:
                print(f"Error during TTS generation: {e}")
                import traceback
                traceback.print_exc()
                error_response = pb_utils.InferenceResponse(
                    output_tensors=[],
                    error=pb_utils.TritonError(f"TTS generation failed: {str(e)}")
                )
                responses.append(error_response)

        return responses
    
    def _extract_word_audio(self, audio_numpy):
        """
        Extract only the word part from "The word is, {word}!" audio
        Uses voice activity detection to find the last speech segment
        """
        try:
            import librosa
            
            # Squeeze to 1D if needed
            audio_1d = audio_numpy.squeeze()
            
            # Detect speech segments (top_db=30 for voice activity detection)
            intervals = librosa.effects.split(audio_1d, top_db=30)
            
            # Take the last segment (the actual word)  
            if len(intervals) > 0:
                start, end = intervals[-1]
                word_audio = audio_1d[start:end]
                
                # Add back batch dimension [1, T]
                return word_audio.reshape(1, -1)
            else:
                # No speech detected, return original
                return audio_numpy
                
        except Exception as e:
            print(f"Warning: Word extraction failed: {e}, returning full audio")
            return audio_numpy

    def finalize(self):
        """
        `finalize` is called when the model is being unloaded.
        """
        print("Cleaning up Chatterbox TTS model...")
        del self.model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
