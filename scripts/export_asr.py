import torch
import os
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
from pathlib import Path

def export_wav2vec2_onnx(model_id, export_path):
    print(f"Loading model {model_id}...")
    processor = Wav2Vec2Processor.from_pretrained(model_id)
    model = Wav2Vec2ForCTC.from_pretrained(model_id)
    model.eval()

    # Create dummy input
    # Wav2Vec2 expects [batch_size, sequence_length]
    dummy_input = torch.randn(1, 16000) 

    # Define paths
    export_dir = Path(export_path)
    export_dir.mkdir(parents=True, exist_ok=True)
    model_path = export_dir / "model.onnx"

    print(f"Exporting to {model_path}...")
    torch.onnx.export(
        model,
        dummy_input,
        str(model_path),
        input_names=['input_values'],
        output_names=['logits'],
        dynamic_axes={
            'input_values': {0: 'batch_size', 1: 'sequence_length'},
            'logits': {0: 'batch_size', 1: 'sequence_length'}
        },
        opset_version=14,
        do_constant_folding=True
    )
    print("Done!")

if __name__ == "__main__":
    MODEL_ID = "facebook/wav2vec2-lv-60-espeak-cv-ft"
    EXPORT_PATH = "model_repository/asr_wav2vec2/1"
    export_wav2vec2_onnx(MODEL_ID, EXPORT_PATH)
