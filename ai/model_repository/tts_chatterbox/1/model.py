import numpy as np
import triton_python_backend_utils as pb_utils
import torch
import os
import sys
import librosa
import logging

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
    
        logging.basicConfig(filename='/models/tts_debug.log', level=logging.INFO, 
                          format='%(asctime)s - %(levelname)s - %(message)s')
        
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
                logging.info(f"Requests: mode={mode}, text='{text}'")
                
                # Process based on mode
                if mode == "word":
                    # Word mode: Add context for better pronunciation
                    full_text = f"The word is, {text}!"
                    logging.info(f"Generating full phrase: '{full_text}'")
                    audio_tensor = self.model.generate(full_text)
                    audio_numpy = audio_tensor.cpu().numpy()
                    
                    # Extract only the word part (last segment)
                    audio_numpy = self._extract_word_audio(audio_numpy, text)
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
                logging.error(f"Error: {e}")
                logging.error(traceback.format_exc())
                error_response = pb_utils.InferenceResponse(
                    output_tensors=[],
                    error=pb_utils.TritonError(f"TTS generation failed: {str(e)}")
                )
                responses.append(error_response)

        return responses
    def _extract_word_audio(self, audio_numpy, debug_text=""):
        """
        Extract only the word part from "The word is, {word}!" audio
        Uses Max Gap strategy: The pause between "The word is," and the {word} 
        should be the largest duration of silence in the generated audio.
        """
        try:
            
            # Squeeze to 1D if needed
            audio_1d = audio_numpy.squeeze()
            duration = len(audio_1d) / 24000.0
            logging.info(f"Full audio duration: {duration:.3f}s, samples: {len(audio_1d)}")
            
            # Detect speech segments (top_db=45)
            intervals = librosa.effects.split(audio_1d, top_db=45)
            
            logging.info(f"Detected {len(intervals)} intervals: {intervals}")
            
            if len(intervals) > 1:
                # Calculate gaps between consecutive intervals
                gaps = []
                for i in range(len(intervals) - 1):
                    current_end = intervals[i][1]
                    next_start = intervals[i+1][0]
                    gap = next_start - current_end
                    gaps.append((gap, i))
                
                # Find the index of the largest gap
                # This likely corresponds to the comma pause: "The word is," <PAUSE> "target"
                if gaps:
                    max_gap, split_idx = max(gaps, key=lambda x: x[0])
                    logging.info(f"Max gap found: {max_gap} samples at index {split_idx}")
                    
                    # We want everything AFTER the split point
                    # intervals[split_idx] is the one before the gap
                    # intervals[split_idx+1] is the one after the gap
                    
                    start_sample = intervals[split_idx+1][0]
                    # End sample is the end of the last interval
                    end_sample = intervals[-1][1]
                    
                    # Add a bit of padding (0.05s = 1200 samples)
                    padding = 1200 
                    start_padded = max(0, start_sample - padding)
                    
                    # Check if end needs padding? Usually fine.
                    end_padded = min(len(audio_1d), end_sample + padding)
                    
                    word_audio = audio_1d[start_padded:end_padded]
                    extracted_duration = len(word_audio) / 24000.0
                    logging.info(f"Extracted segment based on max gap: {start_sample}-{end_sample} -> {start_padded}-{end_padded} ({extracted_duration:.3f}s)")
                    
                    return word_audio.reshape(1, -1)
            
            elif len(intervals) == 1:
                # Only 1 interval detected. 
                # This implies no significant pause was found by librosa at top_db=45.
                # Try a stricter threshold (top_db=30) to see if we can find the gap.
                logging.info("Only 1 interval detected at top_db=45. Trying top_db=30.")
                
                intervals_strict = librosa.effects.split(audio_1d, top_db=30)
                logging.info(f"Detected {len(intervals_strict)} intervals at top_db=30: {intervals_strict}")
                
                if len(intervals_strict) > 1:
                    # Found a split with stricter threshold!
                    # Use Max Gap strategy on these intervals
                    gaps = []
                    for i in range(len(intervals_strict) - 1):
                        current_end = intervals_strict[i][1]
                        next_start = intervals_strict[i+1][0]
                        gap = next_start - current_end
                        gaps.append((gap, i))
                        
                    if gaps:
                        max_gap, split_idx = max(gaps, key=lambda x: x[0])
                        logging.info(f"Max gap found (strict): {max_gap} samples at index {split_idx}")
                        
                        start_sample = intervals_strict[split_idx+1][0]
                        end_sample = intervals_strict[-1][1]
                        
                        # Add padding
                        padding = 1200 
                        start_padded = max(0, start_sample - padding)
                        end_padded = min(len(audio_1d), end_sample + padding)
                        
                        word_audio = audio_1d[start_padded:end_padded]
                        extracted_duration = len(word_audio) / 24000.0
                        logging.info(f"Extracted segment based on strict max gap: {start_padded}-{end_padded} ({extracted_duration:.3f}s)")
                        
                        return word_audio.reshape(1, -1)

                # If still 1 interval, or strict split failed to separate intelligently
                logging.info("Still unable to split clearly. Attempting heuristic crop.")
                
                # Heuristic fallback: If single interval is very long (>1.5s), 
                # assume prompt is first ~0.9s (approx 21600 samples)
                start = intervals[0][0]
                end = intervals[0][1]
                
                # If the total duration is long enough to contain "The word is," + something else
                if (end - start) > 28000: # Reduced from 36000 (1.5s) to ~1.16s
                     logging.info("Single interval is long enough, attempting heuristic crop of prompt.")
                     heuristic_start = start + 22000 # Cut roughly 0.9s
                     if heuristic_start < end:
                         word_audio = audio_1d[heuristic_start:end]
                         return word_audio.reshape(1, -1)

                return audio_numpy
            else:
                # No speech
                logging.info("No speech intervals detected!")
                return audio_numpy
                
        except Exception as e:
            print(f"Warning: Word extraction failed: {e}, returning full audio")
            logging.error(f"Extraction failed: {e}")
            return audio_numpy

    def finalize(self):
        """
        `finalize` is called when the model is being unloaded.
        """
        print("Cleaning up Chatterbox TTS model...")
        del self.model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
