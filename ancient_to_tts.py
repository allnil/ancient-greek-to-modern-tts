#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys
import unicodedata
import re
import argparse


def load_rules(path):
    """Загрузить JSON с правилами."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        sys.stderr.write(f"Ошибка: Файл правил '{path}' не найден.\n")
        sys.exit(1)


def _last_base_char(s: str) -> str:
    """
    Вернуть последнюю "базовую" букву строки (без combining marks).
    Нужно, чтобы 'ά' корректно распознавался как 'α' при проверках контекста.
    """
    if not s:
        return ""
    nfd = unicodedata.normalize("NFD", s)
    for c in reversed(nfd):
        if unicodedata.combining(c) == 0:
            return c.lower()
    return ""


def normalize_polytonic(text: str) -> str:
    """
    Этап 1.
    Нормализуем политонический греческий:
    - NFC нормализация всего текста (чтобы вход, уже в NFD, не ломал логику).
    - NFD разложение посимвольно для анализа combining marks.
    - Rough breathing (῾) -> χ (как "h"-хак под TTS).
    - Iota subscript -> явная ι.
    - Acute/Grave/Circumflex -> один modern tonos (´).
    - Διαλυτικά сохраняем (важно для слогового деления).
    - Апострофы удаляем.
    - Греческий вопросительный ';' -> '?' (чтобы TTS дал интонацию вопроса).
    - Ano teleia '·' и middle dot '·' -> '.' (надежная пауза для TTS).
    """
    # Важно: нормализуем весь вход, иначе NFD-вход развалится на combining-символы
    text = unicodedata.normalize("NFC", text)

    result = []
    apostrophes = {"’", "᾽", "'", "ʼ"}

    # Акценты в Unicode combining marks
    accent_marks = {"\u0301", "\u0300", "\u0342"}  # acute, grave, circumflex
    dialytika_mark = "\u0308"  # diaeresis
    rough_mark = "\u0314"
    iota_sub_mark = "\u0345"

    vowels = "αεηιουωΑΕΗΙΟΥΩ"

    punct_map = {
        ";": "?",   # Greek question mark
        "·": ".",   # ano teleia
        "·": ".",   # middle dot
    }
    # Разрешенная пунктуация (после маппинга)
    pass_punct = set(".;:?!,") | {"—", "–", "-", "…", "(", ")", "[", "]", "«", "»", "\"", "“", "”"}

    for ch in text:
        if ch in apostrophes:
            continue

        if ch in punct_map:
            result.append(punct_map[ch])
            continue

        if ch.isspace():
            result.append(ch)
            continue

        if ch in pass_punct:
            result.append(ch)
            continue

        decomp = unicodedata.normalize("NFD", ch)

        base = None
        marks = []
        for c in decomp:
            if unicodedata.combining(c) == 0 and base is None:
                base = c
            else:
                marks.append(c)

        if base is None:
            result.append(ch)
            continue

        has_rough = rough_mark in marks
        has_iota_sub = iota_sub_mark in marks
        has_dialytika = dialytika_mark in marks
        has_accent = any(m in accent_marks for m in marks)

        base_lower = base.lower()

        # --- Rough breathing -> 'χ' hack ---
        if has_rough:
            # ῥ -> χρ
            if base in "ρΡ":
                result.append("χ")
                result.append("ρ")
                # теоретически акцент на ρ почти не нужен, игнорируем
                has_accent = False

            # rough on vowel
            elif base in vowels:
                # спец-кейс: rough на ι после гласной (οἱ -> χοι)
                if base in "ιΙ" and result:
                    prev_base = _last_base_char(result[-1])
                    if prev_base in "αεηιουω":
                        prev = result.pop()
                        result.append("χ")
                        result.append(prev)
                        result.append("ι")
                        # если ударение было на этой йоте — ставим tonos на ι
                        if has_accent:
                            result[-1] += "\u0301"
                            has_accent = False
                    else:
                        result.append("χ")
                        result.append(base_lower)

                # спец-кейс: rough на υ после гласной (αὑ -> χαυ)
                elif base in "υΥ" and result:
                    prev_base = _last_base_char(result[-1])
                    if prev_base in "αεηιουω":
                        prev = result.pop()
                        result.append("χ")
                        result.append(prev)
                        result.append("υ")
                        if has_accent:
                            result[-1] += "\u0301"
                            has_accent = False
                    else:
                        result.append("χ")
                        result.append(base_lower)

                else:
                    result.append("χ")
                    result.append(base_lower)

            else:
                # rough на согласной (редко) — просто игнорируем rough
                result.append(base_lower)

        else:
            result.append(base_lower)

        # --- Добавляем диакритику на последний символ (обычно это гласная) ---
        # Важно: диэрезис + ударение должны пережить NFC и стать ϊ/ΐ/ϋ/ΰ и т.п.
        if has_dialytika and _last_base_char(result[-1]) in "αεηιουω":
            result[-1] += dialytika_mark

        if has_accent:
            # tonos на последний добавленный символ (обычно это гласная, а не χ)
            result[-1] += "\u0301"

        # --- Iota subscript -> явная ι ---
        if has_iota_sub:
            result.append("ι")

    return unicodedata.normalize("NFC", "".join(result))


def apply_rules(text: str, rules_cfg: dict) -> str:
    """Этап 2. Применение правил из JSON."""
    rules = rules_cfg.get("rules", [])
    # Сначала по приоритету, затем длинные паттерны раньше коротких
    rules = sorted(rules, key=lambda r: (r.get("priority", 9999), -len(r.get("pattern", ""))))

    out = text
    for rule in rules:
        pat = rule.get("pattern", "")
        rep = rule.get("replacement", "")
        if not pat:
            continue
        out = out.replace(pat, rep)
    return out


def split_into_sentences(text: str):
    """
    Разбить на предложения.
    Учитываем: . ! ? ;  (и то, что normalize_polytonic уже перевел ; в ? и ·/· в .)
    """
    parts = re.split(r"([.!;?])", text)
    sentences = []
    buf = ""
    for part in parts:
        if not part:
            continue
        if re.fullmatch(r"[.!;?]", part):
            buf += part
            sent = buf.strip()
            if sent:
                sentences.append(sent)
            buf = ""
        else:
            buf += part
    if buf.strip():
        sentences.append(buf.strip())
    return sentences


def format_with_blank_lines(text: str, repeat: int = 1) -> str:
    """
    Формат вывода:
    - каждое предложение повторяется `repeat` раз подряд (по строке),
    - между блоками предложений — пустая строка.
    """
    sentences = split_into_sentences(text)
    blocks = []
    for sent in sentences:
        lines = [sent] * max(1, repeat)
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def ancient_to_tts(
    text: str,
    rules_cfg: dict,
    add_blank_lines: bool = True,
    repeat: int = 1,
) -> str:
    normalized = normalize_polytonic(text)
    tts_text = apply_rules(normalized, rules_cfg)
    if add_blank_lines:
        return format_with_blank_lines(tts_text, repeat=repeat)
    return tts_text


def main():
    parser = argparse.ArgumentParser(
        description="Ancient Greek to Modern Greek TTS Converter"
    )
    parser.add_argument(
        "--rules", default="rules_tts.json", help="Путь к JSON правилам"
    )
    parser.add_argument("--input", help="Входной файл (иначе stdin)")
    parser.add_argument(
        "--no-blanks", action="store_true", help="Отключить пустые строки"
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="Сколько раз повторять каждое предложение (по строкам)",
    )

    args = parser.parse_args()
    rules_cfg = load_rules(args.rules)

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            input_text = f.read()
    else:
        input_text = sys.stdin.read()

    output_text = ancient_to_tts(
        input_text,
        rules_cfg,
        add_blank_lines=not args.no_blanks,
        repeat=args.repeat,
    )
    sys.stdout.write(output_text)


if __name__ == "__main__":
    main()

