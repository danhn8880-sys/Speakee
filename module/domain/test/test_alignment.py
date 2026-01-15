import json
from module.domain.helper.alignment import align_phonemes
from loguru import logger


def run_alignment_test():
    # 1. Dữ liệu chuẩn từ LLM (Reference)
    llm_ipa_map = {
        "LOOK": ["l", "ʊ", "k"],
        "THE": ["ð", "ə"],
        "THIN": ["θ", "ɪ", "n"],
        "BEIGE": ["b", "eɪ", "dʒ"],
        "FOX": ["f", "ɒ", "k", "s"],
        "SHOULD": ["ʃ", "ʊ", "d"],
        "JUMP": ["dʒ", "ʌ", "m", "p"],
        "OVER": ["əʊ", "v", "ə"],
        "WATER": ["w", "ɔː", "t", "ə"],
        "EACH": ["iː", "tʃ"],
        "DAY": ["d", "eɪ"],
        "SHOWING": ["ʃ", "əʊ", "ɪ", "ŋ"],
        "HOW": ["h", "aʊ"],
        "HES": ["h", "e", "z"],
        "FOILED": ["f", "ɔɪ", "l", "d"],
        "MY": ["m", "aɪ"],
        "PLAN": ["p", "l", "ɑː", "n"],
        "AND": ["æ", "n", "d"],
        "ANSWERED": ["ɑː", "n", "s", "ə", "d"],
        "BIRD": ["b", "ɜː", "d"],
        "BEAUTIFULLY": ["b", "j", "uː", "t", "ɪ", "f", "ʊ", "l", "i"],
        "IN": ["ɪ", "n"],
        "GARDEN": ["ɡ", "ɑː", "d", "n"],
    }

    ref_list = []
    for word_phonemes in llm_ipa_map.values():
        ref_list.extend(word_phonemes)

    # 2. Dữ liệu từ ASR (Hypothesis)
    hyp_list = [
        "l",
        "k",
        "ð",
        "ə",
        "θ",
        "ɪ",
        "n",
        "b",
        "eɪ",
        "ʃ",
        "f",
        "ɑː",
        "k",
        "s",
        "ʃ",
        "ə",
        "d",
        "dʒ",
        "ʌ",
        "m",
        "p",
        "əʊ",
        "v",
        "ə",
        "ð",
        "ə",
        "w",
        "ɑː",
        "t",
        "ə",
        "r",
        "iː",
        "tʃ",
        "d",
        "eɪ",
        "ʃ",
        "əʊ",
        "ɪ",
        "ŋ",
        "h",
        "aʊ",
        "h",
        "iː",
        "z",
        "f",
        "ɔɪ",
        "l",
        "d",
        "m",
        "aɪ",
        "p",
        "l",
        "æ",
        "n",
        "æ",
        "n",
        "d",
        "æ",
        "n",
        "s",
        "ə",
        "d",
        "ð",
        "ə",
        "b",
        "ɜː",
        "d",
        "b",
        "j",
        "uː",
        "t",
        "ɪ",
        "f",
        "əl",
        "l",
        "i",
        "ɪ",
        "n",
        "ð",
        "ə",
        "g",
        "ɑː",
        "d",
        "ə",
        "n",
    ]

    print("=" * 80)
    print(f"{'PHONEME ALIGNMENT TEST':^80}")
    print("=" * 80)

    # 3. So khớp
    errors = align_phonemes(ref_list, hyp_list)

    # 4. Hiển thị (Đã sửa khóa từ 'ref_chunk' sang 'ref_phonemes')
    if not errors:
        print("✅ KHỚP HOÀN HẢO!")
    else:
        print(f"❌ Phát hiện {len(errors)} điểm khác biệt:\n")
        print(
            f"{'Vị trí':<8} | {'Loại lỗi':<12} | {'Chuẩn (Ref)':<15} | {'Thực tế (Hyp)':<15}"
        )
        print("-" * 60)

        for err in errors:
            # SỬA Ở ĐÂY: Dùng đúng tên khóa trong hàm alignment.py của bạn
            ref_val = " ".join(err["ref_phonemes"]) if err["ref_phonemes"] else "-"
            hyp_val = " ".join(err["hyp_phonemes"]) if err["hyp_phonemes"] else "-"

            print(
                f"{err['ref_index']:<8} | {err['type']:<12} | {ref_val:<15} | {hyp_val:<15}"
            )

    # 5. Tính điểm
    correct_count = len(ref_list) - sum(
        1 for e in errors if e["type"] in ["substitute", "delete"]
    )
    accuracy = (correct_count / len(ref_list)) * 100
    print("-" * 80)
    print(f"👉 Tỷ lệ chính xác ước tính: {accuracy:.2f}%")
    print("=" * 80)


if __name__ == "__main__":
    run_alignment_test()
