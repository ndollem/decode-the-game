"""Caption text, word times and cue lookup."""
import difflib

STAGGER = 0.1  # seconds between words popping in when no voice says them


def plain(word):
    return "".join(c for c in word.lower() if c.isalnum() or c == "-")


def parse(text):
    """'*NOMOR 9* DIKEPUNG|TIGA BEK' -> lines of (word, highlighted)."""
    lines, marked = [], False
    for line in text.split("|"):
        words = []
        for raw in line.split():
            if raw.startswith("*"):
                marked = True
            words.append((raw.replace("*", ""), marked))
            if raw.rstrip(".,!?").endswith("*"):
                marked = False
        lines.append(words)
    return lines


def _timed(text, start, end, times=None):
    count, lines = 0, []
    for row in parse(text):
        out = []
        for word, key in row:
            at = times[count] if times else start + count * STAGGER
            out.append({"text": word, "key": key, "at": round(at, 3)})
            count += 1
        lines.append(out)
    return {"start": round(start, 3), "end": round(end, 3), "lines": lines}


def _from_narration(beat, start, length, voiced=None):
    words = [w for w, _, _ in voiced] if voiced else beat.get("narration", "").split()
    if not words:
        return []
    keys = {plain(k) for k in beat.get("keywords", [])}
    chunks = [words[i:i + 4] for i in range(0, len(words), 4)]
    total = sum(len(" ".join(c)) for c in chunks)
    out, clock = [], start
    for number, chunk in enumerate(chunks):
        times = None
        if voiced:
            times = [start + at for _, at, _ in voiced[number * 4:number * 4 + 4]]
            clock = times[0]
            after = (number + 1) * 4
            span = (start + voiced[after][1] if after < len(voiced) else start + length) - clock
        else:
            span = length * len(" ".join(chunk)) / total
        marked = [f"*{w}*" if plain(w) in keys else w for w in chunk]
        text = "|".join(" ".join(marked[i:i + 2]) for i in range(0, len(marked), 2))
        out.append(_timed(text, clock, clock + span, times))
        clock += span
    return out


def _spoken_headlines(blocks, start, length, voiced):
    """Written captions whose words appear at the moment the voice says them."""
    words = [[plain(w) for line in parse(c["text"]) for w, _ in line] for c in blocks]
    flat = [w for group in words for w in group]
    said = [None] * len(flat)
    instead = [None] * len(flat)    # "9" written where "sembilan" is said
    matcher = difflib.SequenceMatcher(None, flat, [plain(w) for w, _, _ in voiced], False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        for k in range(i2 - i1):
            if tag == "equal":
                said[i1 + k] = start + voiced[j1 + k][1]
            elif tag == "replace":
                instead[i1 + k] = start + voiced[min(j1 + k, j2 - 1)][1]
    timed, index, earliest = [], 0, start
    for caption, group in zip(blocks, words):
        heard = said[index:index + len(group)]
        if any(t is not None for t in heard):   # a caption nobody says keeps its own time
            heard = [t if t is not None else other
                     for t, other in zip(heard, instead[index:index + len(group)])]
        index += len(group)
        first = next((t for t in heard if t is not None), start + caption.get("at", 0.0))
        first = earliest = max(first, earliest)
        times, previous = [], None
        for at in heard:
            previous = at if at is not None else (first if previous is None else previous + STAGGER)
            times.append(previous)
        timed.append((caption["text"], first, times))
    ends = [first for _, first, _ in timed[1:]] + [start + length]
    return [_timed(text, first, end, times) for (text, first, times), end in zip(timed, ends)]


def build(beat, start, length, voiced=None):
    """Caption blocks of one beat, in output seconds.

    `voiced` is the beat's spoken words as (word, start, end) from the start of the beat.
    """
    if "captions" not in beat:
        return _from_narration(beat, start, length, voiced)
    if voiced:
        return _spoken_headlines(beat["captions"], start, length, voiced)
    return [_timed(c["text"], start + c.get("at", 0.0), start + c.get("until", length),
                   [start + t for t in c["words_at"]] if "words_at" in c else None)
            for c in beat["captions"]]


def cue_time(blocks, word):
    for block in blocks:
        for line in block["lines"]:
            for item in line:
                if plain(item["text"]) == plain(word):
                    return item["at"]
    return None
