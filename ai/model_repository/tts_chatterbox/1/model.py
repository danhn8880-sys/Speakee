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
        print("Chatterbox TTS model initialized on", self.device)

    def execute(self, requests):
        """
        `execute` is called for every request.
        """
        responses = []
        for request in requests:
            # Get input tensor
            text_tensor = pb_utils.get_input_tensor_by_name(request, "TEXT")
            text_data = text_tensor.as_numpy()
            
            # Convert bytes to string (text_data is likely an array of strings as bytes)
            if text_data.dtype.type is np.object_ or text_data.dtype.type is np.bytes_:
                text = text_data[0].decode('utf-8')
            else:
                text = str(text_data[0])

            try:
                # Generate audio
                # Note: ChatterboxInference.generate returns a torch.Tensor [1, T]
                audio_tensor = self.model.generate(text)
                audio_numpy = audio_tensor.cpu().numpy()

                # Create output tensor
                output_tensor = pb_utils.Tensor("AUDIO", audio_numpy.astype(np.float32))
                
                # Create response
                inference_response = pb_utils.InferenceResponse(output_tensors=[output_tensor])
                responses.append(inference_response)
            except Exception as e:
                print(f"Error during TTS generation: {e}")
                error_response = pb_utils.InferenceResponse(
                    output_tensors=[],
                    error=pb_utils.TritonError(f"TTS generation failed: {str(e)}")
                )
                responses.append(error_response)

        return responses

    def finalize(self):
        """
        `finalize` is called when the model is being unloaded.
        """
        print("Cleaning up Chatterbox TTS model...")
        del self.model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
