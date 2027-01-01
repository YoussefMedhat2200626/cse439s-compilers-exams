#!/usr/bin/env python3
"""Generate studio-quality English Qwen3-TTS ('aiden') voiceover WAVs for the Compilers Exam Algorithms video."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

WORK = Path("/home/goldest/algos_video")
WAV_DIR = WORK / "en_wav"
WAV_DIR.mkdir(parents=True, exist_ok=True)

SPEAKER = "aiden"
INSTRUCT = "Speak in a clear, energetic, confident computer science instructor voice with crisp pacing and natural pauses."

SCENES = [
    {
        "id": "00_intro",
        "chapter": "00 · All 5 High-Yield Compilers Exam Algorithms",
        "text": (
            "Welcome to your ultimate speed-memorization guide for the five most frequently asked algorithms in Design of Compilers! "
            "Every single rule in this video comes straight from the official lecture slides, paired with a five-second memory hook so you can write it word-for-word under exam pressure. "
            "We'll cover General Left Recursion Removal, FIRST and FOLLOW sets, LL one Table Construction, the two SLR one conditions, plus the bonus LL one Syntax Tree modification!"
        ),
    },
    {
        "id": "01_left_rec",
        "chapter": "01 · General Left Recursion Removal (Asked 6×)",
        "text": (
            "Algorithm one — asked six times: General Left Recursion Removal, Chapter Four Part One, Slides thirty-five and thirty-six. "
            "Memorize the hook: Substitute Earlier, Clean Current! "
            "The outer loop runs i from one to n for your current nonterminal A i. "
            "The inner loop runs j from one to i minus one for every earlier nonterminal A j: "
            "whenever A i has a rule starting with A j followed by beta, replace A j with all of A j's current choices alpha one through alpha k, keeping beta at the end. "
            "After the inner loop ends, remove immediate left recursion on A i — never A j — then close the outer loop! "
            "Watch it live on S goes to A a or b, and A goes to A c or S d or epsilon: "
            "at i equals one, S has no earlier nonterminals. "
            "At i equals two, j equals one, we plug S's choices into S d to get A a d and b d. "
            "Now A has immediate left recursion on A c and A a d — clean A into b d A prime or A prime, and A prime into c A prime, a d A prime, or epsilon. Done!"
        ),
    },
    {
        "id": "02_first_follow",
        "chapter": "02 · FIRST ('Dominoes') & FOLLOW ('$, Right Neighbor, Parent')",
        "text": (
            "Algorithms two and three: FIRST and FOLLOW sets — repeat until no set changes. "
            "For FIRST, think Dominoes! "
            "Rule one: if X is a terminal or epsilon, FIRST of X is just X itself. "
            "Rule two: for a production X goes to X one, X two, up to X n, take FIRST of X one minus epsilon. "
            "If X one can vanish into epsilon, the domino falls and you take FIRST of X two minus epsilon, and so on. "
            "Only if every single domino vanishes do you add epsilon to FIRST of X! "
            "Now for FOLLOW, memorize three words: Dollar, Right Neighbor, Parent! "
            "Rule one: the start symbol always gets dollar. "
            "Rule two: in any production B goes to alpha A gamma, look at A's right neighbor gamma and add FIRST of gamma minus epsilon. "
            "Rule three: if gamma can vanish into epsilon — or A is at the very end — inherit FOLLOW of the parent B!"
        ),
    },
    {
        "id": "03_ll1_table",
        "chapter": "03 · Algorithm for Constructing LL(1) Parsing Tables (Slide 35)",
        "text": (
            "Algorithm four — asked five times: constructing LL one parsing tables, straight from Chapter Four Part Two, Slide thirty-five! "
            "Memorize all three exact slide steps for each production A goes to alpha: "
            "Step one: find FIRST of alpha, and for each terminal in FIRST of alpha, make entry A goes to alpha in the table. "
            "Step two: if FIRST of alpha contains epsilon as terminal, then find Follow of A, and for each terminal in Follow of A, make entry A goes to epsilon in the table. "
            "Step three: if FIRST of alpha contains epsilon and Follow of A contains dollar as terminal, then make entry A goes to epsilon in the table for the dollar! "
            "Quick memory hook: FIRST puts A goes to alpha in; epsilon falls back to Follow terminals and dollar with A goes to epsilon. "
            "If every table entry has at most one production, the grammar is LL one!"
        ),
    },
    {
        "id": "04_slr1_and_ast",
        "chapter": "04 · The SLR(1) Parsing Algorithm (Slides 4–5) & Bonus LL(1) AST Mod",
        "text": (
            "Algorithm five: the SLR one Parsing Algorithm, verbatim from Chapter Five Part Two, Slides four and five! "
            "Let s be the current state at the top of the parsing stack. Three actions define the entire algorithm: "
            "One, Shift: if state s contains an item A goes to alpha dot X beta where X is a terminal, and X is the next input token, "
            "shift the current input token onto the stack, and push the new state containing A goes to alpha X dot beta. "
            "Two, Reduce or Accept: if state s contains the complete item A goes to gamma dot, and the next input token is in Follow of A, reduce by A goes to gamma! "
            "If the rule is S prime goes to S and the next token is dollar, that's Accept! "
            "Otherwise, remove gamma and all of its corresponding states from the stack, back up in the DFA to the state where gamma began, push A onto the stack, and push the new state! "
            "Three, Error: if neither case one nor case two applies, declare an error! "
            "And here is your bonus — asked five times: write the unified LL one parsing algorithm WITH syntax-tree construction built straight into the loop! "
            "First, initialize the parsing stack with the start symbol and a second Tree stack with dollar. "
            "Inside the while loop, you have three branches: "
            "One, Match: pop the terminal, and if it holds a value like a number or identifier, push a leaf node onto the Tree stack, then advance input. "
            "Two, Generate: pop A and push X n down to X one — including any embedded hash markers like E prime goes to plus n hash E prime! "
            "Three, Action Marker: if top of the parsing stack is hash, pop hash, pop its child nodes from the Tree stack, build the parent node, and push it back onto the Tree stack! "
            "At the end, if both stack and input equal dollar, accept — the root of your syntax tree sits right on top of the Tree stack!"
        ),
    },
    {
        "id": "05_recap",
        "chapter": "05 · 5-Second Exam-Day Cheat Sheet",
        "text": (
            "Lock in all six memory hooks before you walk into the exam: "
            "Left Recursion: Substitute Earlier, Clean Current. "
            "FIRST: Dominoes. "
            "FOLLOW: Dollar, Right Neighbor, Parent. "
            "LL one Table: FIRST puts it in, epsilon falls back to FOLLOW. "
            "SLR one Conditions: Terminal not in FOLLOW, and FOLLOWs Disjoint. "
            "And Syntax Trees: Extra Stack, Hash Markers, Delay. "
            "Write them cleanly, check your loop bounds, and grab every single algorithm mark. Good luck!"
        ),
    },
]


def main():
    print("Loading Qwen3-TTS-12Hz-1.7B-CustomVoice on CUDA...", flush=True)
    model = Qwen3TTSModel.from_pretrained(
        "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
        device_map="cuda:0",
        dtype=torch.bfloat16,
    )
    durations = {}
    for sc in SCENES:
        out_wav = WAV_DIR / f"{sc['id']}.wav"
        print(f"Synthesizing {sc['id']}...", flush=True)
        wavs, sr = model.generate_custom_voice(
            text=sc["text"], language="English", speaker=SPEAKER, instruct=INSTRUCT
        )
        audio = np.asarray(wavs[0], dtype=np.float32)
        full = np.concatenate([audio, np.zeros(int(sr * 0.45), dtype=np.float32)])
        sf.write(str(out_wav), full, sr)
        dur = round(len(full) / float(sr), 3)
        durations[sc["id"]] = dur
        print(f"  -> {out_wav.name}: {dur:.2f}s @ {sr}Hz", flush=True)
    (WAV_DIR / "durations.json").write_text(json.dumps(durations, indent=2), encoding="utf-8")
    (WAV_DIR / "scenes.json").write_text(json.dumps(SCENES, indent=2), encoding="utf-8")
    tot = sum(durations.values())
    print(f"ALL {len(SCENES)} ALGORITHMS SCENES READY! Total: {tot:.1f}s ({tot/60:.2f} min)", flush=True)


if __name__ == "__main__":
    main()
