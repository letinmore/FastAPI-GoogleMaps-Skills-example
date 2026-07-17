"""
Prompt/text analysis logic.

Pure functions, no FastAPI imports here — keeps business logic testable
and decoupled from the web layer, per the project's separation-of-concerns
convention (routes vs logic vs config).
"""

import re


def analyze_prompt(text: str) -> dict:
    stripped = text.strip()
    words = stripped.split()
    word_count = len(words)
    char_count = len(stripped)

    sentences = [s for s in re.split(r"[.!?]+", stripped) if s.strip()]
    sentence_count = max(len(sentences), 1 if word_count else 0)

    avg_word_length = (
        sum(len(w) for w in words) / word_count if word_count else 0.0
    )

    # Heuristic complexity score (0-10): rewards longer sentences and varied
    # vocabulary, penalizes extremely short or extremely repetitive text.
    unique_words = len(set(w.lower().strip(".,!?;:") for w in words))
    lexical_variety = unique_words / word_count if word_count else 0
    avg_sentence_len = word_count / sentence_count if sentence_count else 0

    complexity_score = min(
        10.0, round((avg_sentence_len * 0.4 + avg_word_length * 0.6) * lexical_variety, 2)
    )

    flags = []
    if word_count == 0:
        flags.append("empty_text")
    elif word_count < 3:
        flags.append("too_short")
    if word_count > 500:
        flags.append("too_long")
    if word_count and not re.search(r"[.!?]", stripped):
        flags.append("no_punctuation")
    if word_count and lexical_variety < 0.4:
        flags.append("repetitive")

    return {
        "word_count": word_count,
        "char_count": char_count,
        "sentence_count": sentence_count,
        "avg_word_length": round(avg_word_length, 2),
        "complexity_score": complexity_score,
        "flags": flags,
    }
