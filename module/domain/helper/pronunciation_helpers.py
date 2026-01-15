"""
Helper functions for pronunciation assessment
"""

from typing import List, Dict, Any, Set


def calculate_pronunciation_score(
    errors: List[Dict[str, Any]], total_phonemes: int
) -> float:
    """Calculate pronunciation score (0-10)"""
    if not errors:
        return 10.0

    error_weights = {"substitute": 1.0, "delete": 0.8, "insert": 0.6}

    total_penalty = sum(
        error_weights.get(error.get("type", "substitute"), 1.0) for error in errors
    )

    if total_phonemes == 0:
        return 0.0

    error_rate = (total_penalty / total_phonemes) * 10  # Changed to 10-point scale
    score = max(0, 10 - error_rate)

    return round(score, 2)


def format_errors_and_score(
    errors: List[Dict[str, Any]],
    word_map: Dict[str, List[int]],
    ref_list: List[str],
) -> dict:
    """Format alignment errors and calculate score"""
    if not errors:
        return {
            "status": "perfect",
            "message": "Tuyệt vời! Không phát hiện lỗi sai nào.",
            "errors": {},
            "overall_score": 10.0,  # Changed to 10-point scale
        }

    # Build index_to_word_map
    index_to_word_map = {}
    for word, indices in word_map.items():
        for idx in indices:
            index_to_word_map[idx] = word

    # Group errors by word
    error_by_word = {}
    for error in errors:
        word_name = index_to_word_map.get(error["ref_index"])

        if word_name not in error_by_word:
            error_by_word[word_name] = []

        err_type = error["type"]

        # Safe access to phoneme chunks
        ref_phonemes_list = error.get("ref_phonemes", [])
        hyp_phonemes_list = error.get("hyp_phonemes", [])

        ref_phonemes = " ".join(ref_phonemes_list)
        hyp_phonemes = " ".join(hyp_phonemes_list)

        if err_type == "substitute":
            error_by_word[word_name].append(
                f"bạn đã phát âm /{ref_phonemes}/ thành âm /{hyp_phonemes}/"
            )
        elif err_type == "delete":
            error_by_word[word_name].append(f"bạn đã thiếu âm /{ref_phonemes}/")
        elif err_type == "insert":
            error_by_word[word_name].append(f"bạn đã thêm âm /{hyp_phonemes}/")

    # Format error descriptions
    error_descriptions = {
        word: ", ".join(err_list) for word, err_list in error_by_word.items()
    }

    # Calculate score
    overall_score = calculate_pronunciation_score(errors, len(ref_list))

    return {
        "status": "error",
        "message": f"Phát hiện {len(error_descriptions)} từ phát âm sai.",
        "errors": error_descriptions,
        "overall_score": overall_score,
    }


def extract_mispronounced_words(
    errors: List[Dict[str, Any]], word_map: Dict[str, List[int]]
) -> List[str]:
    """
    Extract list of unique words that have pronunciation errors

    Args:
        errors: List of error dictionaries
        word_map: Mapping of words to phoneme indices

    Returns:
        List of mispronounced words
    """
    if not errors or not word_map:
        return []

    # Build index_to_word_map for reverse lookup
    index_to_word_map = {}
    for word, indices in word_map.items():
        for idx in indices:
            index_to_word_map[idx] = word

    mispronounced_words: Set[str] = set()

    for error in errors:
        # Get the reference index where the error started
        ref_idx = error.get("ref_index")

        # Only consider errors mapped to a word (insertions might be tricky if not careful,
        # but typically aligned to connection points)
        if ref_idx is not None and ref_idx in index_to_word_map:
            word = index_to_word_map[ref_idx]
            if word:
                mispronounced_words.add(word)

    return list(mispronounced_words)
