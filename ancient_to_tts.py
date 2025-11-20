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


def normalize_polytonic(text: str) -> str:
    """
    Этап 1.
    Нормализуем политонический греческий:
    - NFD разложение.
    - Rough breathing (῾) -> χ.
    - Iota subscript (ῳ) -> явная ι.
    - ВСЕ виды ударений (´ ` ῀) -> один современный тонос (´).
    - Апострофы удаляем.
    """
    result = []
    apostrophes = {"’", "᾽", "'", "ʼ"}
    # Коды древних ударений в Unicode (Combining marks)
    # 0301: Acute (острое), 0300: Grave (тупое), 0342: Circumflex (облеченное)
    accent_marks = {"\u0301", "\u0300", "\u0342"}
    vowels = "αεηιουωΑΕΗΙΟΥΩ"

    for ch in text:
        if ch in apostrophes:
            continue

        if ch.isspace() or ch in ".;:?!·,":
            result.append(ch)
            continue

        decomp = unicodedata.normalize("NFD", ch)
        base = None
        marks = []
        has_accent = False  # Флаг: было ли ударение

        for c in decomp:
            if unicodedata.combining(c) == 0 and base is None:
                base = c
            else:
                marks.append(c)
                if c in accent_marks:
                    has_accent = True

        if base is None:
            result.append(ch)
            continue

        has_rough = "\u0314" in marks
        has_iota_sub = "\u0345" in marks

        # --- Логика Rough Breathing (χ) ---
        if base in "ρΡ" and has_rough:
            result.append("χρ")
        elif base in vowels and has_rough:
            # Спец-кейс 1: rough на ι после гласной (οἱ -> χοι)
            if base in "ιΙ" and result:
                prev_char_nfc = unicodedata.normalize("NFC", result[-1])
                # Проверяем, является ли предыдущий символ гласной
                if prev_char_nfc[-1].lower() in "αεοηω":
                    prev = result.pop()
                    result.append("χ")
                    result.append(prev)
                    result.append("ι")
                    # Если ударение было на этой йоте (οἷ), сохраняем его на ней
                    if has_accent:
                        result[-1] += "\u0301"
                        has_accent = False  # Сбрасываем, чтобы не добавить дважды
                else:
                    result.append("χ")
                    result.append(base.lower())

            # Спец-кейс 2: rough на υ после гласной (αὑ -> χαυ)
            elif base in "υΥ" and result:
                prev_char_nfc = unicodedata.normalize("NFC", result[-1])
                if prev_char_nfc[-1].lower() in "αεηοω":
                    prev = result.pop()
                    result.append("χ")
                    result.append(prev)
                    result.append("υ")
                    if has_accent:
                        result[-1] += "\u0301"
                        has_accent = False
                else:
                    result.append("χ")
                    result.append(base.lower())
            else:
                result.append("χ")
                result.append(base.lower())
        else:
            result.append(base.lower())

        # --- Восстанавливаем ударение (превращаем в Tonos) ---
        if has_accent:
            # Добавляем Tonos к последнему добавленному символу
            result[-1] += "\u0301"

        # --- Iota subscript ---
        if has_iota_sub:
            result.append("ι")

    # Важно: собираем обратно в NFC, чтобы a + ´ стало ά
    return unicodedata.normalize("NFC", "".join(result))


def apply_rules(text: str, rules_cfg: dict) -> str:
    """Этап 2. Применение правил из JSON."""
    rules = sorted(rules_cfg["rules"], key=lambda r: r["priority"])
    out = text
    for rule in rules:
        out = out.replace(rule["pattern"], rule["replacement"])
    return out


def format_with_blank_lines(text: str) -> str:
    # Используем простой regex для сплита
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
    return "\n\n".join(sentences)


def ancient_to_tts(text: str, rules_cfg: dict, add_blank_lines: bool = True) -> str:
    normalized = normalize_polytonic(text)
    tts_text = apply_rules(normalized, rules_cfg)
    if add_blank_lines:
        return format_with_blank_lines(tts_text)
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

    args = parser.parse_args()

    rules_cfg = load_rules(args.rules)

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            input_text = f.read()
    else:
        input_text = sys.stdin.read()

    output_text = ancient_to_tts(
        input_text, rules_cfg, add_blank_lines=not args.no_blanks
    )
    sys.stdout.write(output_text)


if __name__ == "__main__":
    main()
