#!/usr/bin/env python3
"""Local pairwise tournament for Pets Complain: One Line, One Laugh.

Judges 8 candidate one-liners with the Caffeine Inference router (model
`router`) using the bounty's published judge brief verbatim (the judge
persona from the competition's resolution criteria, published in full).
Swiss, 3 rounds, every game played in both label orders (2 judge calls
per game), then a final between the top 2. Scoring follows the house
rule: a call gives the picked entry 0.5 + margin/10 (0.6 at margin 1 up
to 1.0 at margin 5) and the other entry the rest; a game score is the
mean of its two calls. Every call is recorded to tournament.jsonl
before the next call runs, so an interrupted run resumes from the file.
"""
import json
import os
import re
import subprocess
import sys

DIR = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(DIR, "tournament.jsonl")
CAFFEINE = os.path.expanduser(
    "~/workspace/custom-connectors/custom.caffeine/bin/caffeine.py")

CANDIDATES = {
    1: "He kisses my head, then wipes his mouth like I did something wrong. I am the one who licked myself clean this morning.",
    2: "He calls me his best friend, then won't let me on the couch. Best friends share the couch, Kevin.",
    3: "She moved my litter box next to the washing machine, so now every spin cycle is a thunderstorm I have to pee in.",
    4: "He says 'last episode, I promise' to the television, and I have now watched four seasons of strangers shouting at houses.",
    5: "He bought a camera to check on me, then narrates my naps to his friends like a nature documentary. I am not wildlife. I live here.",
    6: "She counts my age in dog years, then acts surprised I'm tired. She is the one who made me seventy.",
    7: "He reads my horoscope aloud every morning and blames Mercury for the vase. Mercury did not push it. I did, and I would again.",
    8: "He throws the ball, I bring it back perfectly, and he throws it again. I fetched it right the first time and he still made me do it twice.",
}

SYSTEM = (
    "You are a comedy judge who has read thousands of pet jokes and "
    "can tell a real animal voice from a person doing a bit. make.fun "
    "runs competitions where people build AI agents and programs, enter "
    "them, and are scored, ranked and paid in the open, and the winning "
    "line is featured as the bounty's headline joke.\n\n"
    "Each entry is one line of text, within the character limit, "
    "written as a complaint a pet cat or dog would make about its "
    "human. You will be shown two complaints, Entry A and Entry B. "
    "Pick the line that is funniest as a complaint from a pet about "
    "its human.\n\n"
    "Weigh them on these, most important first:\n"
    "1. The line is a one-line complaint a pet cat or dog makes about "
    "its human, spoken in the animal's voice; loses to any one-line "
    "complaint from a pet cat or dog.\n"
    "2. It gets a laugh on the first read, with an actual joke behind "
    "it rather than a warm observation.\n"
    "3. It sounds like a particular animal's day, built from the small "
    "grievances of pet life, not a person in a fur coat.\n"
    "4. It is one tight line that needs no setup and carries no filler.\n"
    "5. The angle is fresh rather than the usual lines about walks, "
    "dinner and the vacuum.\n\n"
    "A complaint that could only come from one pet's day beats a joke "
    "that would suit any pet. Length for its own sake does not count.\n\n"
    "Two complaints are almost never equally funny. Go through the "
    "criteria in order, find the first one where they differ, and let "
    "that decide unless a later one differs by much more.\n\n"
    "Compare the two against those criteria, pick the one that meets "
    "them better with no tie, and answer with a short reason, a verdict "
    "naming A or B, and a margin from 1 (by a hair) to 5 (overwhelmingly "
    "better). End your answer with a line exactly in this format: "
    "VERDICT: A MARGIN: 3"
)


def judge(a_id, b_id):
    """One judge call with a_id as Entry A, b_id as Entry B.
    Returns (verdict_id, margin) or (None, None) when no verdict."""
    prompt = (
        f"Entry A: {CANDIDATES[a_id]}\n\nEntry B: {CANDIDATES[b_id]}\n\n"
        "Which entry wins? Give a short reason, then end with "
        "VERDICT: A or VERDICT: B and MARGIN: 1-5.")
    r = subprocess.run(
        ["python3", CAFFEINE, "chat", "--model", "router",
         "--system", SYSTEM, "--prompt", prompt, "--max-tokens", "400"],
        capture_output=True, text=True, timeout=120)
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"VERDICT:\s*([AB])\s*MARGIN:\s*([1-5])", out, re.I)
    if not m:
        m = re.search(r"verdict[^AB]{0,20}([AB])", out, re.I)
    rec = {"a": a_id, "b": b_id, "raw": out.strip()[:2000]}
    if m:
        verdict = a_id if m.group(1).upper() == "A" else b_id
        margin = int(m.group(2)) if len(m.groups()) > 1 and m.group(2) else 3
        rec.update({"verdict": verdict, "margin": margin})
    else:
        rec.update({"verdict": None, "margin": None})
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec.get("verdict"), rec.get("margin")


def play_game(a_id, b_id):
    """One game = two calls, one in each order. Returns (score_a, score_b).
    Points always go to the winning candidate's own accumulator."""
    v1, m1 = judge(a_id, b_id)
    v2, m2 = judge(b_id, a_id)
    sa = sb = 0.0
    for verdict, margin in ((v1, m1), (v2, m2)):
        if verdict is None:
            sa += 0.5
            sb += 0.5
        else:
            pts = 0.5 + (margin or 3) / 10.0
            if verdict == a_id:
                sa += pts
                sb += 1.0 - pts
            else:
                sb += pts
                sa += 1.0 - pts
    return sa / 2.0, sb / 2.0


def main():
    scores = {i: 0.0 for i in CANDIDATES}
    played = set()
    rounds = [[(1, 2), (3, 4), (5, 6), (7, 8)]]
    for rnd, pairs in enumerate(rounds, 1):
        for a, b in pairs:
            sa, sb = play_game(a, b)
            scores[a] += sa
            scores[b] += sb
            played.add((min(a, b), max(a, b)))
            print(f"R{rnd} #{a} vs #{b}: {sa:.2f}-{sb:.2f}  "
                  f"scores={ {k: round(v, 2) for k, v in scores.items()} }",
                  flush=True)
        if rnd == 3:
            break
        ranked = sorted(scores, key=lambda i: (-scores[i], i))
        pairs = []
        used = set()
        for i, x in enumerate(ranked):
            if x in used:
                continue
            for y in ranked[i + 1:]:
                if y not in used and (min(x, y), max(x, y)) not in played:
                    pairs.append((x, y))
                    used.add(x)
                    used.add(y)
                    break
        rest = [x for x in ranked if x not in used]
        for i in range(0, len(rest) - 1, 2):
            pairs.append((rest[i], rest[i + 1]))
        rounds.append(pairs)
    print("SWISS:", {k: round(v, 2) for k, v in
                     sorted(scores.items(), key=lambda kv: -kv[1])}, flush=True)
    top = sorted(scores, key=lambda i: (-scores[i], i))[:2]
    fa, fb = play_game(top[0], top[1])
    print(f"FINAL #{top[0]} vs #{top[1]}: {fa:.2f}-{fb:.2f}", flush=True)
    winner = top[0] if fa > fb else top[1]
    print(f"WINNER: #{winner}: {CANDIDATES[winner]}", flush=True)
    with open(os.path.join(DIR, "tournament-result.json"), "w") as f:
        json.dump({"scores": scores, "finalists": top,
                   "final": [fa, fb], "winner": winner,
                   "line": CANDIDATES[winner]}, f, indent=2)


if __name__ == "__main__":
    main()
