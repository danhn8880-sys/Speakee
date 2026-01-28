import numpy as np
import triton_python_backend_utils as pb_utils
import torch
import torchaudio
import os
import sys
import logging
import time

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
                
                total_start = time.time()
                
                # Process based on mode
                if mode == "word":
                    # Word mode: Add context for better pronunciation
                    full_text = f"The word is, {text}!"
                    logging.info(f"Generating full phrase: '{full_text}'")
                    
                    generate_start = time.time()
                    audio_tensor = self.model.generate(full_text)
                    audio_numpy = audio_tensor.cpu().numpy()
                    print(f"⏱️ [DEBUG] TTS model.generate (word mode): {time.time() - generate_start:.4f}s")
                    
                    # Extract only the word part (last segment)
                    extract_start = time.time()
                    audio_numpy = self._extract_word_audio(audio_numpy, text)
                    print(f"⏱️ [DEBUG] TTS word extraction: {time.time() - extract_start:.4f}s")
                else:
                    # Sentence mode: Generate as-is
                    generate_start = time.time()
                    audio_tensor = self.model.generate(text)
                    audio_numpy = audio_tensor.cpu().numpy()
                    print(f"⏱️ [DEBUG] TTS model.generate (sentence mode): {time.time() - generate_start:.4f}s")
                
                print(f"⏱️ [DEBUG] TTS total inference time: {time.time() - total_start:.4f}s")
                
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
        
        Uses torch-based silence detection instead of librosa for faster performance.
        """
        try:
            # Squeeze to 1D if needed
            audio_1d = audio_numpy.squeeze()
            duration = len(audio_1d) / 24000.0
            logging.info(f"Full audio duration: {duration:.3f}s, samples: {len(audio_1d)}")
            
            # Detect speech segments using torch (equivalent to librosa.effects.split)
            intervals = self._split_on_silence_torch(audio_1d, top_db=45)
            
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
                if gaps:
                    max_gap, split_idx = max(gaps, key=lambda x: x[0])
                    logging.info(f"Max gap found: {max_gap} samples at index {split_idx}")
                    
                    start_sample = intervals[split_idx+1][0]
                    end_sample = intervals[-1][1]
                    
                    # Add padding (0.05s = 1200 samples)
                    padding = 1200 
                    start_padded = max(0, start_sample - padding)
                    end_padded = min(len(audio_1d), end_sample + padding)
                    
                    word_audio = audio_1d[start_padded:end_padded]
                    extracted_duration = len(word_audio) / 24000.0
                    logging.info(f"Extracted segment based on max gap: {start_sample}-{end_sample} -> {start_padded}-{end_padded} ({extracted_duration:.3f}s)")
                    
                    return word_audio.reshape(1, -1)
            
            elif len(intervals) == 1:
                # Try stricter threshold
                logging.info("Only 1 interval detected at top_db=45. Trying top_db=30.")
                
                intervals_strict = self._split_on_silence_torch(audio_1d, top_db=30)
                logging.info(f"Detected {len(intervals_strict)} intervals at top_db=30: {intervals_strict}")
                
                if len(intervals_strict) > 1:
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
                        
                        padding = 1200 
                        start_padded = max(0, start_sample - padding)
                        end_padded = min(audio_1d.shape[0], end_sample + padding)
                        
                        word_audio = audio_1d[start_padded:end_padded]
                        extracted_duration = len(word_audio) / 24000.0
                        logging.info(f"Extracted segment based on strict max gap: {start_padded}-{end_padded} ({extracted_duration:.3f}s)")
                        
                        return word_audio.reshape(1, -1)

                # Heuristic fallback
                logging.info("Still unable to split clearly. Attempting heuristic crop.")
                
                start = intervals[0][0]
                end = intervals[0][1]
                
                if (end - start) > 28000:
                     logging.info("Single interval is long enough, attempting heuristic crop of prompt.")
                     heuristic_start = start + 22000
                     if heuristic_start < end:
                         word_audio = audio_1d[heuristic_start:end]
                         return word_audio.reshape(1, -1)

                return audio_numpy
            else:
                logging.info("No speech intervals detected!")
                return audio_numpy
                
        except Exception as e:
            print(f"Warning: Word extraction failed: {e}, returning full audio")
            logging.error(f"Extraction failed: {e}")
            return audio_numpy
    
    def _split_on_silence_torch(self, audio_1d, top_db=45, frame_length=2048, hop_length=512):
        """
        Torch-based equivalent to librosa.effects.split.
        Detects non-silent intervals in audio.
        
        Args:
            audio_1d: 1D numpy array of audio samples
            top_db: Threshold in dB below reference to consider as silence
            frame_length: Length of analysis frame
            hop_length: Hop between frames
            
        Returns:
            List of [start, end] sample indices for non-silent regions
        """
        # Convert to torch tensor
        audio_tensor = torch.from_numpy(audio_1d).float()
        
        # Calculate RMS energy per frame
        # Unfold into frames
        if len(audio_tensor) < frame_length:
            return [[0, len(audio_tensor)]]
        
        # Pad audio to make it divisible by hop_length
        pad_length = (frame_length - hop_length) // 2
        audio_padded = torch.nn.functional.pad(audio_tensor, (pad_length, pad_length))
        
        # Create frames using unfold
        frames = audio_padded.unfold(0, frame_length, hop_length)
        
        # Calculate RMS energy for each frame
        rms = torch.sqrt(torch.mean(frames ** 2, dim=1) + 1e-10)
        
        # Convert to dB
        ref = rms.max()
        if ref == 0:
            return [[0, len(audio_1d)]]
        
        db = 20 * torch.log10(rms / ref + 1e-10)
        
        # Find frames above threshold
        is_speech = db > -top_db
        
        # Find contiguous regions
        intervals = []
        in_speech = False
        start_frame = 0
        
        for i, speech in enumerate(is_speech):
            if speech and not in_speech:
                start_frame = i
                in_speech = True
            elif not speech and in_speech:
                # Convert frame indices to sample indices
                start_sample = start_frame * hop_length
                end_sample = i * hop_length
                intervals.append([start_sample, end_sample])
                in_speech = False
        
        # Handle case where audio ends during speech
        if in_speech:
            start_sample = start_frame * hop_length
            end_sample = len(audio_1d)
            intervals.append([start_sample, end_sample])
        
        return intervals if intervals else [[0, len(audio_1d)]]

    def finalize(self):
        """
        `finalize` is called when the model is being unloaded.
        """
        print("Cleaning up Chatterbox TTS model...")
        del self.model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
