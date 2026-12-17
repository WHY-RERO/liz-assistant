from __future__ import annotations

import json

from app_paths import data_path

DEFAULT_WORDS: list[dict] = []


def _path():
    return data_path("memory", "ozel_kelimeler.json")


def load_words() -> list[dict]:
    path = _path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(DEFAULT_WORDS, ensure_ascii=False, indent=2), encoding="utf-8")
        return list(DEFAULT_WORDS)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [w for w in data if isinstance(w, dict) and str(w.get("dogru", "")).strip()]
    except Exception:
        return []


def save_custom_word(correct: str, misheard: str = "") -> str:
    correct = (correct or "").strip()
    if not correct:
        return "Kelime kaydedilemedi: dogru kelime bos olamaz."
    variants = [v.strip() for v in (misheard or "").split(",") if v.strip()]
    words = load_words()
    for w in words:
        if w["dogru"].casefold() == correct.casefold():
            known = {k.casefold() for k in w.get("karisan", [])}
            w["karisan"] = list(w.get("karisan", [])) + [v for v in variants if v.casefold() not in known]
            break
    else:
        words.append({"dogru": correct, "karisan": variants})
    _path().write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
    extra = f" ({', '.join(variants)} ile karistirilmayacak)" if variants else ""
    return f"Kelime listesine eklendi: {correct}{extra}. Bir sonraki baglantidan itibaren gecerli."


def words_context() -> str:
    words = load_words()
    if not words:
        return ""
    lines = [
        "[ÖZEL İSİMLER VE KELİMELER]",
        "Kullanıcı aşağıdaki kelimeleri sık kullanır. Ses tanıma bunları benzer kelimelerle karıştırabilir.",
        "Karışan bir kelimeyi duyduğunda, bağlam uygunsa kullanıcının aslında doğru kelimeyi söylediğini varsay ve doğru yazımı kullan.",
    ]
    for w in words:
        alts = ", ".join(w.get("karisan", []))
        lines.append(f"- {w['dogru']}" + (f" (şunlarla karışabilir: {alts})" if alts else ""))
    return "\n".join(lines)
