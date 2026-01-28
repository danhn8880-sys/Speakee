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
    word_locations: List[Dict[str, Any]],
    ref_list: List[str],
) -> dict:
    """
    Format alignment errors and calculate score with detailed word-level feedback

    Args:
        errors: Alignment errors
        word_locations: List of word info [{'word': 'THE', 'start_index': 0, 'end_index': 2, 'phonemes': [...]}]
        ref_list: Full reference phoneme list
    """

    # 1. Initialize Word Feedback List
    words_feedback = []

    # Map index to word info for error lookup
    # Because word_locations are ordered and cover the whole ref_list disjointly (mostly),
    # we can map each index to a specific word index in word_locations
    index_to_word_idx = {}
    for w_idx, w_info in enumerate(word_locations):
        for p_idx in range(w_info["start_index"], w_info["end_index"]):
            index_to_word_idx[p_idx] = w_idx

    # 2. Map errors to specific words
    errors_by_word_idx = {}
    for error in errors:
        ref_idx = error.get("ref_index")
        if ref_idx is not None and ref_idx in index_to_word_idx:
            w_idx = index_to_word_idx[ref_idx]
            if w_idx not in errors_by_word_idx:
                errors_by_word_idx[w_idx] = []
            errors_by_word_idx[w_idx].append(error)

    # 3. Build simplified feedback for each word
    error_count = 0

    for w_idx, w_info in enumerate(word_locations):
        word_text = w_info["word"]
        w_errors = errors_by_word_idx.get(w_idx, [])
        word_phonemes = w_info["phonemes"]

        is_error = len(w_errors) > 0
        
        # Check if we should ignore this word (function words, fillers)
        if is_error and should_skip_tts(word_text):
            is_error = False
            
        if is_error:
            error_count += 1

        words_feedback.append(
            {
                "word": word_text,
                "index": w_idx,
                "is_error": is_error,
                "ipa": "".join(word_phonemes) if is_error else None,
                "audio_url": None,  # Will be filled by TritonClient for error words
            }
        )

    # 4. Calculate overall score
    overall_score = calculate_pronunciation_score(errors, len(ref_list))

    # Determine overall status
    status = "perfect" if not errors else "error"
    message = (
        "Tuyệt vời! Không phát hiện lỗi sai nào."
        if status == "perfect"
        else f"Phát hiện {error_count} từ chưa chuẩn."
    )

    return {
        "status": status,
        "message": message,
        "score": overall_score,
        "words": words_feedback,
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
            if word and not should_skip_tts(word):
                mispronounced_words.add(word)

    return list(mispronounced_words)


# List of words to skip TTS generation (function words, fillers, etc.)
SKIP_TTS_WORDS: Set[str] = {
    # 1. Articles
    "a", "an", "the",
    # 2. Prepositions
    "in", "on", "at", "to", "for", "of", "by", "with", "from", "up",
    "about", "into", "over", "after", "under", "above", "below", "through",
    "during", "before", "against", "between", "out", "off", "down",
    # 3. Function words (Auxiliary verbs, Pronouns, Conjunctions)
    # Auxiliary verbs
    "do", "does", "did", "have", "has", "had", "am", "is", "are", "was", "were",
    "be", "been", "being", "can", "could", "will", "would", "shall", "should",
    "may", "might", "must",
    # Pronouns
    "i", "you", "he", "she", "it", "we", "they",
    "me", "him", "her", "us", "them",
    "my", "your", "his", "its", "our", "their",
    "mine", "yours", "hers", "ours", "theirs",
    "myself", "yourself", "himself", "herself", "itself", "ourselves", "themselves",
    "this", "that", "these", "those",
    # Conjunctions
    "and", "but", "so", "or", "nor", "yet", "for",
    "if", "because", "while", "when", "where", "how", "after", "before", "until", "unless",
    # 4. Fillers
    "uh", "um", "ah", "er", "like", "okay", "right", "yeah", "yep", "nope",
}


def should_skip_tts(word: str) -> bool:
    """
    Check if TTS generation should be skipped for this word.
    Skips single letters, function words, articles, prepositions, fillers, etc.
    """
    if not word:
        return True
    
    # Skip single letters (e.g., I, S, M)
    if len(word) == 1:
        return True

    return word.lower() in SKIP_TTS_WORDS
