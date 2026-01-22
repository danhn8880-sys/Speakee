"""
IPA generator using eng-to-ipa library
Replaces slow LLM calls (~8s) with fast offline conversion (~10ms)
"""

import re
from typing import Optional, Dict, List
from loguru import logger

# Use eng-to-ipa for fast offline IPA conversion
try:
    import eng_to_ipa as ipa
    HAS_ENG_TO_IPA = True
except ImportError:
    HAS_ENG_TO_IPA = False
    logger.warning("eng-to-ipa not installed")

# ============= Configuration =============

# Danh sách các âm ghép cần tách để khớp với ASR
PHONEME_SPLIT_MAP = {
    "pr": ["p", "r"],
    "tr": ["t", "r"],
    "dr": ["d", "r"],
    "st": ["s", "t"],
    "nd": ["n", "d"],
    "pl": ["p", "l"],
    "keɪ": ["k", "eɪ"],
    "ɛ": ["e"],  # Normalize ɛ to e
}

# ============= Helpers =============


def force_split_phonemes(phonemes: List[str]) -> List[str]:
    """Split compound phonemes to match ASR output format."""
    new_phonemes = []
    for p in phonemes:
        if p in PHONEME_SPLIT_MAP:
            new_phonemes.extend(PHONEME_SPLIT_MAP[p])
        else:
            new_phonemes.append(p)
    return new_phonemes


def clean_ipa_string(ipa_str: str) -> List[str]:
    """
    Clean IPA string from eng-to-ipa:
    - Remove stress markers
    - Split into individual phonemes
    """
    # Remove stress markers and other symbols
    for char in ["ˈ", "ˌ", ".", "-", " "]:
        ipa_str = ipa_str.replace(char, "")
    
    # Define common diphthongs and long vowels to preserve as single units
    preserved_units = [
        "aɪ", "aʊ", "eɪ", "ɔɪ", "əʊ", "oʊ",  # Diphthongs
        "iː", "uː", "ɑː", "ɔː", "ɜː", "ɛː",  # Long vowels
        "tʃ", "dʒ", "θ", "ð", "ŋ", "ʃ", "ʒ",  # Consonant digraphs
    ]
    
    # Parse IPA string into phoneme list
    phonemes = []
    i = 0
    while i < len(ipa_str):
        matched = False
        # Try to match 2-char units first
        if i + 2 <= len(ipa_str):
            chunk = ipa_str[i:i+2]
            if chunk in preserved_units:
                phonemes.append(chunk)
                i += 2
                matched = True
        
        if not matched and i < len(ipa_str):
            phonemes.append(ipa_str[i])
            i += 1
    
    return phonemes


def parse_word_ipa(text: str) -> Dict[str, List[str]]:
    """
    Convert text to word-level IPA using eng-to-ipa library.
    Returns dict mapping uppercase words to phoneme lists.
    """
    words = re.findall(r'\b\w+\b', text)
    ipa_map = {}
    
    for word in words:
        word_upper = word.upper()
        ipa_str = ipa.convert(word.lower())
        
        # Handle unknown words (marked with *)
        if '*' in ipa_str:
            ipa_str = ipa_str.replace('*', '')
        
        phonemes = clean_ipa_string(ipa_str)
        phonemes = force_split_phonemes(phonemes)
        
        if phonemes:
            ipa_map[word_upper] = phonemes
    
    return ipa_map


# ============= IPA Generator =============

async def get_ipa_from_llm(text: str) -> Optional[Dict[str, List[str]]]:
    """
    Generate IPA phoneme map from text.
    Uses eng-to-ipa library for fast offline conversion (~10ms).
    
    Args:
        text: Input text (e.g., "Tell me a story")

    Returns:
        Dict mapping words to IPA phoneme lists
        Example: {"TELL": ["t", "ɛ", "l"], "ME": ["m", "i"], ...}
        None if error
    """
    try:
        logger.info(f"Generating IPA from text: '{text}'")
        
        if not HAS_ENG_TO_IPA:
            logger.error("eng-to-ipa not available")
            return None
        
        ipa_map = parse_word_ipa(text)
        logger.info(f"✓ IPA generated: {ipa_map}")
        return ipa_map

    except Exception as e:
        logger.error(f"IPA generation error: {e}", exc_info=True)
        return None
