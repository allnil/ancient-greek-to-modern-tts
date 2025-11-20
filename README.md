# 🏛️ Ancient Greek to Modern TTS Converter

**Turn Ancient Greek texts into audio with Erasmian pronunciation.**

This tool prepares Ancient Greek text (Polytonic) for modern Text-to-Speech engines (like **ElevenLabs**). It rewrites the words phonetically so that a robot trained on Modern Greek will sound as close as possible to the Classical pronunciation.

-----

## ✨ Features

  * ✅ **Accent Preservation:** Converts ancient polytonic accents into the modern *tonos* so the robot uses the correct intonation.
  * ✅ **Erasmian Vowels:** `η` → `ε` (reads as "e", not "i"), breaks diphthongs (`αι` → `άϊ`).
  * ✅ **Classical Consonants:** `β` → `μπ` (sound [b]), `ζ` → `τζ` (sound [dz]).
  * ✅ **Rough Breathing:** Simulates the "h" sound (Rough breathing) using `χ` (e.g., `ha`, `he`).
  * ✅ **Two Modes:** Stable (Core) and Experimental (Hard Gamma).

-----

## 📦 Installation

You don't need to install complex libraries. Everything works on pure Python.

### 1\. Install Python

If you don't have it, download it from [python.org](https://www.python.org/).
Verify installation in your terminal:

```bash
python3 --version
```

### 2\. Download Project Files

Create a folder and place these 3 files inside:

1.  `ancient_to_tts.py` (The converter script)
2.  `rules_core.json` (Standard rules)
3.  `rules_hardcore.json` (Rules with "Hard Gamma")

-----

## 🚀 How to Run

The tool runs via the command line. It takes text from an input file (`input.txt`) and saves the result to an output file (`output.txt`).

### Step 1. Prepare your text

Create a file named `input.txt` in the project folder and paste your Ancient Greek text there.
*Example:*

> Ἡ ἀνάγκη δουλοῖ τοὺς ἀνθρώπους.

### Step 2. Run the conversion

#### 🟢 Option A: Stable Mode (Recommended)

Uses `rules_core.json`. This is the most reliable and pleasant-sounding option.

**Mac/Linux:**

```bash
python3 ancient_to_tts.py --rules rules_core.json < input.txt > output.txt
```

**Windows (PowerShell/CMD):**

```powershell
python ancient_to_tts.py --rules rules_core.json --input input.txt > output.txt
```

*(Note: If `> output.txt` doesn't work on Windows, the script prints to the screen by default).*

#### 🟠 Option B: Hardcore Mode (Experimental)

Uses `rules_hardcore.json`. Enables the transformation `γε` → `γκε` (forces a hard [g] sound instead of the modern soft [y]). Use this if you want the "hardest" possible antique sound.

```bash
python3 ancient_to_tts.py --rules rules_hardcore.json < input.txt > output.txt
```

### Step 3. Get the result

Open `output.txt`.
You will see something like:

> χε ανάγκε δουλόϊ τούς ανθρώπους.

Copy this text and paste it into **ElevenLabs** (select a Greek model).

-----

## ⚙️ Customizing Rules (JSON)

You can tweak the logic by editing the `.json` files.

**Rule Structure:**

```json
{
  "name": "rule_name",
  "priority": 20,      // Lower number = runs EARLIER
  "pattern": "η",      // Find this
  "replacement": "ε"   // Replace with this
}
```

**Priorities (Important to respect):**

  * **10:** Special words & exceptions (`βιῇ` → `μπιέ`).
  * **15:** Hard Gamma (only in Hardcore).
  * **20-21:** Diphthongs (`αι`, `ευ`, `αυ`).
  * **30:** Consonants (`β`, `ζ`).
  * **40+:** Vowels (`η` → `ε`).

-----

## 🧐 Before & After Examples

| Original (Ancient) | Result (TTS Ready) | Why? |
| :--- | :--- | :--- |
| **ἀνάγκη** | `ανάγκε` | `η` replaced by `ε` to sound like "Eh". |
| **βίος** | `μπίος` | `β` replaced by `μπ` to sound like [b]. |
| **Ζεύς** | `Τζεύς` | `ζ` → `τζ` for the [dz] sound. |
| **παλαιούς** | `παλαϊούς` | Diphthong broken (`ϊ`) to read "a-i", not "e". |
| **Ἕλληνες** | `Χέλλενες` | `Rough` breathing replaced by `Χ` (audible aspiration). |

-----

## 🛠️ Troubleshooting

**Q: I get a `UnicodeDecodeError`.**
A: Ensure your `input.txt` is saved with **UTF-8** encoding.

**Q: The TTS reads Upsilon (`υ`) as "i", but I want "u" (ü).**
A: This is a necessary compromise. Modern Greek engines cannot pronounce the [y] (ü) sound. We keep it as [i] to avoid confusing it with [u] (`ου`).

**Q: The text looks weird (`χε`, `μπ`).**
A: It's supposed to\! This text is not for human reading; it is a "phonetic score" for the robot.

-----

*(c) 2025 Ancient Greek TTS Project*