# Mapping từ ARPA sang IPA Hybrid
ARPA_TO_IPA_HYBRID_MAP = {
    # Vowels (monophthongs)
    "AA": "ɑː",  # father
    "AE": "æ",   # cat
    "AH": "ʌ",   # cut (stressed)
    "AO": "ɔː",  # thought
    "EH": "ɛ",   # bed (hybrid)
    "ER": "ɚ",   # bird (hybrid r-colored)
    "IH": "ɪ",   # bit
    "IY": "iː",  # beet
    "UH": "ʊ",   # book
    "UW": "uː",  # boot
    
    # Diphthongs
    "AW": "aʊ",  # how
    "AY": "aɪ",  # hide
    "EY": "eɪ",  # hay
    "OW": "oʊ",  # go (hybrid)
    "OY": "ɔɪ",  # boy
    
    # Consonants
    "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f",
    "G": "ɡ",    # green (hybrid with hook)
    "HH": "h", "JH": "dʒ", "K": "k", "L": "l",
    "M": "m", "N": "n", "NG": "ŋ", "P": "p",
    "R": "ɹ",    # red (hybrid approximant)
    "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "V": "v",
    "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ",
}

# Mapping từ IPA Hybrid sang IPA Standard
IPA_HYBRID_TO_STANDARD_MAP = {
    # Vowels
    "ɛ": "e",      # bed
    "ɚ": "ɜː",     # bird (r-colored)
    "ɐ": "ʌ",      # cup (near-open central)
    "ᵻ": "ɪ",      # roses (small capital i)
    "oʊ": "əʊ",    # go
    
    # Consonants  
    "ɡ": "g",      # green (remove hook)
    "ɹ": "r",      # red (approximant)
    
    # R-colored vowels
    "ɑːɹ": "ɑː",   # car
    "ɜːɹ": "ɜː",   # bird
}


def translate_arpa_to_ipa_hybrid(phoneme_text_original: str) -> str:
    """
    Chuyển đổi ARPA phoneme sang IPA Hybrid.
    
    Args:
        phoneme_text_original: ARPA phoneme (VD: "AH0", "IY1", "T")
    
    Returns:
        IPA Hybrid symbol (VD: "ə", "iː", "t")
    """
    phoneme_arpa = phoneme_text_original.upper().rstrip("012")
    stress = phoneme_text_original[len(phoneme_arpa):]
    
    # Xử lý đặc biệt cho AH (schwa vs wedge)
    if phoneme_arpa == "AH":
        return "ə" if stress == "0" else "ʌ"
            
    return ARPA_TO_IPA_HYBRID_MAP.get(phoneme_arpa, phoneme_arpa.lower())


def translate_ipa_hybrid_to_standard(ipa_hybrid_text: str) -> str:
    """
    Chuyển đổi IPA Hybrid sang IPA Standard (chuẩn quốc tế).
    
    Args:
        ipa_hybrid_text: Chuỗi IPA hybrid (VD: "m ɪ s t ɚ")
    
    Returns:
        Chuỗi IPA chuẩn (VD: "m ɪ s t ɜː")
    """
    result = ipa_hybrid_text
    
    # Sắp xếp theo độ dài giảm dần để xử lý các ký tự dài trước
    for hybrid, standard in sorted(IPA_HYBRID_TO_STANDARD_MAP.items(), 
                                   key=lambda x: len(x[0]), 
                                   reverse=True):
        result = result.replace(hybrid, standard)
    
    return result


if __name__ == "__main__":
    # Test ARPA -> IPA Hybrid
    print("=== ARPA -> IPA Hybrid Conversion ===")
    test_arpa = [
        ("AH0", "ə"),   # schwa
        ("AH1", "ʌ"),   # wedge
        ("IY1", "iː"),  # beet
        ("EH", "ɛ"),    # bed (hybrid)
        ("ER", "ɚ"),    # bird (hybrid)
        ("OW", "oʊ"),   # go (hybrid)
        ("R", "ɹ"),     # red (hybrid)
        ("G", "ɡ"),     # green (hybrid)
    ]
    
    for arpa, expected in test_arpa:
        result = translate_arpa_to_ipa_hybrid(arpa)
        status = "✓" if result == expected else "✗"
        print(f"{status} {arpa:6s} -> {result:4s} (expected: {expected})")
    
    # Test IPA Hybrid -> IPA Standard
    print("\n=== IPA Hybrid -> IPA Standard Conversion ===")
    hybrid_text = "m ɪ s t ɚ k w ɪ l t ɚ ɹ ɪ z ð ɪ ɐ p ɑː s əl ʌ v ð ə m ɪ d əl k l æ s ᵻ z æ n d w iː ɑːɹ ɡ l æ d t ə w ɛ l k ə m h ɪ z ɡ ɑː s p əl"
    standard_text = translate_ipa_hybrid_to_standard(hybrid_text)
    
    print(f"Hybrid:   {hybrid_text}")
    print(f"Standard: {standard_text}")
    
    # Kiểm tra các ký tự đã thay đổi
    print("\n=== Changed Symbols ===")
    hybrid_symbols = set(hybrid_text.split())
    standard_symbols = set(standard_text.split())
    changed_from = hybrid_symbols - standard_symbols
    changed_to = standard_symbols - hybrid_symbols
    
    if changed_from:
        print(f"Hybrid only:   {sorted(changed_from)}")
        print(f"Standard only: {sorted(changed_to)}")
    else:
        print("No changes")