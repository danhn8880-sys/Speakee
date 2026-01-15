"""
Alignment module for pronunciation assessment
Copied from ai/pronunciation/services/alignment_service.py
Self-contained - no dependencies on ai/ directory
"""

import jiwer
from typing import List, Dict, Any
from loguru import logger


def align_phonemes(ref_list: List[str], hyp_list: List[str]) -> List[Dict[str, Any]]:
    """
    Align reference and hypothesis phoneme sequences using edit distance

    Args:
        ref_list: Reference phoneme list (from LLM)
        hyp_list: Hypothesis phoneme list (from ASR)

    Returns:
        List of alignment errors with:
        - type: 'substitute', 'delete', or 'insert'
        - ref_index: Starting index in reference
        - ref_phonemes: Reference phoneme chunk
        - hyp_phonemes: Hypothesis phoneme chunk
    """
    try:
        # Convert lists to strings for jiwer
        ref_str = " ".join(ref_list)
        hyp_str = " ".join(hyp_list)

        # Use jiwer for alignment
        alignment_result = jiwer.process_words(ref_str, hyp_str)
        alignments = alignment_result.alignments[0]

    except Exception as e:
        logger.error(f"Alignment error: {e}", exc_info=True)
        return []

    errors = []

    # Process alignment chunks
    for chunk in alignments:
        chunk_type = chunk.type  # 'equal', 'substitute', 'delete', 'insert'

        if chunk_type == "equal":
            continue  # Skip correct phonemes

        # Extract error information
        ref_start_idx = chunk.ref_start_idx
        ref_end_idx = chunk.ref_end_idx
        hyp_start_idx = chunk.hyp_start_idx
        hyp_end_idx = chunk.hyp_end_idx

        ref_chunk = ref_list[ref_start_idx:ref_end_idx]
        hyp_chunk = hyp_list[hyp_start_idx:hyp_end_idx]

        errors.append(
            {
                "type": chunk_type,
                "ref_index": ref_start_idx,
                "ref_phonemes": ref_chunk,
                "hyp_phonemes": hyp_chunk,
            }
        )

    logger.debug(f"Alignment errors: {errors}")
    return errors
