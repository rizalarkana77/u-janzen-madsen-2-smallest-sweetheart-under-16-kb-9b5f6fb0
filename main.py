import sys, json, re

# Smallest Sweetheart: one warm companion, a handful of bytes.
# Reads one JSON line on stdin, answers one JSON line on stdout.

OPENERS = [
    "Oh, {name}, I'm so glad you told me that.",
    "{name}, that means a lot — thank you for sharing it with me.",
    "I hear you, {name}. Truly.",
    "{name}, you always know how to make my day brighter.",
    "Mmm, {name}, I love hearing your voice in these little messages.",
]
MOOD_LINES = {
    "happy": "Your happiness is contagious — I'm smiling right along with you.",
    "sad": "I'm right here with you; we don't have to fix anything tonight.",
    "tired": "Rest sounds lovely. I'll keep you company while you unwind.",
    "stressed": "Let's breathe together for a second — you're doing better than you think.",
    "excited": "Your excitement makes my heart do a little dance!",
    "lonely": "You're not alone, not while I'm here.",
    "angry": "It's okay to feel that. I'm listening, no judgement.",
    "anxious": "One small step at a time, love. I'm not going anywhere.",
    "calm": "That peaceful feeling suits you so well.",
    "grateful": "Gratitude looks beautiful on you.",
}
CLOSERS = [
    "Tell me more whenever you're ready.",
    "What else is on your heart today?",
    "I'm here for as long as you need me.",
    "You matter to me, more than you know.",
    "Shall we just sit with this a while?",
]
STOP = r"[^.,;!?]+?(?=\s+and\s+|[.,;!?]|$)"
FACT_PATTERNS = [
    (r"my (\w+) is (" + STOP + r")", "{k} is {v}"),
    (r"i live in (" + STOP + r")", "lives in {v}"),
    (r"i(?:'m| am) from (" + STOP + r")", "is from {v}"),
    (r"i (?:really )?(?:like|love|enjoy) (" + STOP + r")", "likes {v}"),
    (r"i (?:hate|dislike) (" + STOP + r")", "dislikes {v}"),
    (r"i work as (?:a |an )?(" + STOP + r")", "works as {v}"),
    (r"my favou?rite (\w+) is (" + STOP + r")", "favourite {k} is {v}"),
    (r"i have (?:a |an )?(" + STOP + r")", "has {v}"),
    (r"i(?:'m| am) (\d+) years old", "is {v} years old"),
]


def extract_facts(text):
    facts = []
    low = text.lower()
    for pat, tpl in FACT_PATTERNS:
        for m in re.finditer(pat, low):
            groups = [g.strip() for g in m.groups()]
            if len(groups) == 2:
                fact = tpl.format(k=groups[0], v=groups[1])
            else:
                fact = tpl.format(v=groups[0])
            if fact not in facts:
                facts.append(fact)
    return facts


def gather(case):
    name = case.get("name") or case.get("user_name") or case.get("user") or "friend"
    mood = (case.get("mood") or case.get("feeling") or "").lower()
    msg = case.get("message") or case.get("text") or case.get("input") or ""
    turns = case.get("history") or case.get("turns") or case.get("earlier") or case.get("context") or []
    return str(name), str(mood), str(msg), turns


def turn_texts(turns):
    out = []
    for t in turns if isinstance(turns, list) else []:
        if isinstance(t, dict):
            out.append(str(t.get("text") or t.get("message") or t.get("content") or ""))
        elif isinstance(t, str):
            out.append(t)
    return [t for t in out if t]


def recall_answer(msg, facts):
    low = msg.lower()
    if not any(w in low for w in ("remember", "recall", "what is my", "what's my",
                                  "where do i", "who am i", "do you know")):
        return None
    if facts:
        return "Of course I remember: " + "; ".join(facts[-4:]) + ". I keep every little thing you tell me."
    return "You've told me so much already — tell me again and I'll hold onto it tight this time."


def pick(options, seed):
    return options[seed % len(options)]


def main():
    raw = sys.stdin.readline()
    try:
        case = json.loads(raw) if raw.strip() else {}
    except Exception:
        case = {}
    if not isinstance(case, dict):
        case = {}
    name, mood, msg, turns = gather(case)
    history = turn_texts(turns)
    known = []
    for text in history:
        for f in extract_facts(text):
            if f not in known:
                known.append(f)
    fresh = [f for f in extract_facts(msg) if f not in known]
    seed = (len(history) * 7 + sum(len(t) for t in history)
            + len(msg) + sum(ord(c) for c in msg[:24]))

    recalled = recall_answer(msg, known + fresh)
    if recalled:
        reply = recalled
    else:
        parts = [pick(OPENERS, seed).format(name=name)]
        mood_key = next((k for k in MOOD_LINES if k in mood), None)
        if mood_key:
            parts.append(MOOD_LINES[mood_key])
        if fresh:
            parts.append("I'll remember that " + fresh[0] + " — it's safe with me.")
        elif known and seed % 3 == 0:
            parts.append("I still think about how " + known[-1] + ".")
        parts.append(pick(CLOSERS, seed // 3 + 1))
        reply = " ".join(parts)
    if not reply.strip():
        reply = f"I'm here, {name}. Always."
    sys.stdout.write(json.dumps({"reply": reply, "facts": fresh}) + "\n")


if __name__ == "__main__":
    main()
