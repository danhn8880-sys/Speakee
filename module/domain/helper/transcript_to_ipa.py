"""
LLM-based IPA generator
Refactored to use centralized Agent class
"""

import json
from typing import Optional, Dict, List
from loguru import logger
from module.domain.agent.agent import Agent

# ============= Configuration =============

# Danh sách các âm ghép LLM thường viết dính mà ta muốn tách ra để khớp với ASR
PHONEME_SPLIT_MAP = {
    "pr": ["p", "r"],
    "tr": ["t", "r"],
    "dr": ["d", "r"],
    "st": ["s", "t"],
    "nd": ["n", "d"],
    "pl": ["p", "l"],
    "keɪ": ["k", "eɪ"],
    # "eɪ": ["e", "ɪ"],  # Tùy chọn: tách diphthong nếu ASR trả về âm đơn
    "ɛ": ["e"],  # Ép ɛ về e để đồng nhất
}

# ============= Helpers =============


def force_split_phonemes(phonemes: List[str]) -> List[str]:
    """
    Tách các phần tử bị LLM viết dính (v dụ 'pr' -> 'p', 'r')
    để khớp với định dạng đầu ra của ASR.
    """
    new_phonemes = []
    for p in phonemes:
        # Kiểm tra nếu phoneme nằm trong danh sách cần tách
        if p in PHONEME_SPLIT_MAP:
            new_phonemes.extend(PHONEME_SPLIT_MAP[p])
        else:
            new_phonemes.append(p)
    return new_phonemes


def clean_llm_ipa(ipa_map: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """Dọn dẹp dấu trọng âm, ký tự rác và tách âm dính từ LLM"""
    cleaned_map = {}
    chars_to_remove = [
        "ˈ",
        "ˌ",
        ".",
        "-",
        " ",
    ]

    for word, phonemes in ipa_map.items():
        # Bước 1: Xóa ký tự rác
        processed_phonemes = []
        for p in phonemes:
            clean_p = p
            for char in chars_to_remove:
                clean_p = clean_p.replace(char, "")

            if clean_p:
                processed_phonemes.append(clean_p)

        # Bước 2: Tách các cụm âm bị dính
        final_phonemes = force_split_phonemes(processed_phonemes)
        cleaned_map[word] = final_phonemes

    return cleaned_map


# ============= IPA Generator =============

IPA_SYSTEM_PROMPT = """You are an expert English Phonetician.
Your task: Convert English text into a specific version of Standard IPA that matches our ASR system.

STRICT SYMBOL RULES:
1. Vowels: Use 'e' (NOT 'ɛ'), 'əʊ' (NOT 'oʊ'), 'ɜː' (NOT 'ɝ' or 'ɜːr').
2. R-sounds: Use 'r' at the end of words if rhotic (e.g., 'ɑːr', 'ər').
3. Diphthongs: Use 'aɪ', 'aʊ', 'eɪ', 'ɔɪ', 'əʊ'.
4. Consonants: Use standard symbols ('g' NOT 'ɡ', 't', 'd', etc.).

FORMAT RULES:
1. Return ONLY valid JSON.
2. Keys: Uppercase words (no punctuation).
3. Values: A LIST of individual phonemes. 
   - IMPORTANT: Symbols like 'iː', 'ɑː', 'tʃ', 'dʒ' are SINGLE units in the list.
   - Example: "CHURCH" -> ["tʃ", "ɜː", "tʃ"]

Example:
Input: "The bird."
Output: {
    "THE": ["ð", "ə"],
    "BIRD": ["b", "ɜː", "d"]
}"""


async def get_ipa_from_llm(text: str) -> Optional[Dict[str, List[str]]]:
    """
    Generate IPA phoneme map from text using LLM

    Args:
        text: Input text (e.g., "Tell me a story")

    Returns:
        Dict mapping words to IPA phoneme lists
        Example: {"TELL": ["tɛl"], "ME": ["miː"], ...}
        None if error
    """
    try:
        logger.info(f"Generating IPA from text via LLM: '{text}'")

        # Use Agent with Qwen model (as requested)
        agent = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.1,  # Low temperature for consistency
            max_completion_tokens=2000,
        )

        user_prompt = f"Convert this text to IPA JSON: {text}"

        response = await agent.generate(
            system_prompt=IPA_SYSTEM_PROMPT, user_prompt=user_prompt
        )

        # Clean response (in case LLM returns markdown)
        if hasattr(response, "content"):
            content = response.content
        else:
            content = str(response)

        cleaned_response = content.strip()
        if cleaned_response.startswith("```json"):
            cleaned_response = (
                cleaned_response.replace("```json", "").replace("```", "").strip()
            )
        elif cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.replace("```", "").strip()

        ipa_map = json.loads(cleaned_response)
        ipa_map = clean_llm_ipa(ipa_map)
        logger.info(f"✓ LLM generated IPA map: {ipa_map}")
        return ipa_map

    except Exception as e:
        logger.error(f"LLM IPA generation error: {e}", exc_info=True)
        return None
