#!/usr/bin/env python3
"""
humanize.py - strip the machine fingerprint out of a draft.

Three passes, in this order:

  1. INVISIBLE   delete or normalise the characters a human keyboard never
                 produces: zero-width joiners, word joiners, soft hyphens,
                 BOMs, Unicode tag characters, non-breaking and narrow spaces.
                 These survive copy-paste and are the most mechanical tell in
                 any generated text. Joiners that build an emoji or a
                 non-Latin word are kept: see keep_invisible().
  2. TYPOGRAPHIC em dash -> comma, en dash -> hyphen, curly quotes -> straight,
                 ellipsis -> three dots, bullet -> hyphen.
  3. LEXICAL     replace the slop lexicon in slop.json with plain words,
                 preserving capitalisation and leaving URLs untouched.

Structural tells (rule-of-three, "not just X, it's Y", hashtag walls) are
REPORTED, never auto-rewritten - rewriting a sentence's shape needs judgement,
so that is the model's job, not a regex's.

Usage
  python3 humanize.py draft.txt
  python3 humanize.py draft.txt --report
  pbpaste | python3 humanize.py - --report
  python3 humanize.py draft.txt --json
  python3 humanize.py draft.txt -o clean.txt
"""

import argparse
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "slop.json")

URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")

ZWJ, ZWNJ, VS16 = "‍", "‌", "️"
BLACK_FLAG = "\U0001F3F4"


def utf8_stdio():
    """Print UTF-8 whatever the console says.

    Windows consoles default to a legacy code page (cp1252) that cannot
    encode emoji or most non-Latin scripts, and printing a post with one in it
    would crash with UnicodeEncodeError.
    """
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def _pictographic(c):
    cp = ord(c)
    return 0x1F000 <= cp <= 0x1FAFF or (cp >= 0x2190 and unicodedata.category(c) == "So")


def _emoji_modifier(c):
    """Characters that sit between an emoji and the joiner after it."""
    return c == VS16 or 0x1F3FB <= ord(c) <= 0x1F3FF


def _script_letter(c):
    """A letter or mark beyond Latin: Devanagari, Arabic, Persian and the
    other scripts that use joiners to choose a glyph form."""
    return ord(c) > 0x024F and unicodedata.category(c)[0] in "LM"


def keep_invisible(text):
    """Indices of invisible characters that are doing a job and must stay.

    - A zero-width joiner between two emoji builds one emoji (the coder,
      the family, the rainbow flag). Deleting it splits the picture apart.
    - Tag characters after a black flag spell a subdivision flag (England,
      Scotland, Wales). Deleting them leaves a plain black flag.
    - Joiners and non-joiners inside Indic, Arabic or Persian words choose
      the letter forms. Deleting them changes how the word is written.
    - Direction marks belong in text that contains right-to-left script.
    - A no-break space next to French guillemets or before ; : ! ? is
      French typography, not an artefact.
    """
    keep = set()
    n = len(text)
    # The marks themselves are classed right-to-left, so they cannot count as
    # evidence of RTL text, or a stray mark in English would protect itself.
    rtl = any(unicodedata.bidirectional(c) in ("R", "AL") and unicodedata.category(c) != "Cf"
              for c in text)
    i = 0
    while i < n:
        c = text[i]
        if c in (ZWJ, ZWNJ):
            j = i - 1
            while j >= 0 and _emoji_modifier(text[j]):
                j -= 1
            prev = text[j] if j >= 0 else ""
            nxt = text[i + 1] if i + 1 < n else ""
            if prev and nxt:
                if c == ZWJ and _pictographic(prev) and _pictographic(nxt):
                    keep.add(i)
                elif _script_letter(text[i - 1]) and _script_letter(nxt):
                    keep.add(i)
        elif c == BLACK_FLAG:
            j = i + 1
            while j < n and 0xE0020 <= ord(text[j]) <= 0xE007E:
                j += 1
            if j > i + 1 and j < n and ord(text[j]) == 0xE007F:
                keep.update(range(i + 1, j + 1))
                i = j + 1
                continue
        elif c in "‎‏؜" and rtl:
            keep.add(i)
        elif c in "  ":
            prev = text[i - 1] if i else ""
            nxt = text[i + 1] if i + 1 < n else ""
            if prev == "«" or (nxt and nxt in "»;:!?"):
                keep.add(i)
        i += 1
    return keep


def lex_regex(entry, eat_punct=False):
    """The pattern for one lexicon entry.

    A find that ends in punctuation ("what are your thoughts?") cannot end on
    \\b: there is no word boundary between "?" and the end of a line, so it
    would never match. `not_before` is a regex for what must not follow.
    """
    find = entry["find"]
    core = re.escape(find).replace(r"\ ", r"\s+")
    start = r"\b" if re.match(r"\w", find) else r"(?<!\w)"
    end = r"\b" if re.search(r"\w$", find) else ""
    core = start + core + end
    if entry.get("not_before"):
        core += "(?!" + entry["not_before"] + ")"
    if eat_punct:
        core += r"[ \t]*[,:]?"
    return re.compile(core, re.IGNORECASE)


def lex_finditer(entry, text, eat_punct=False):
    """Matches for one entry, skipping those its context guards rule out.

    `not_after` lists words that must not come straight before the find:
    "customer journey" is a term, not slop, and "a harness" is a noun.
    """
    guard = entry.get("not_after")
    guard_re = re.compile(r"\b(?:" + guard + r")\s+$", re.IGNORECASE) if guard else None
    for m in lex_regex(entry, eat_punct).finditer(text):
        if guard_re and guard_re.search(text, 0, m.start()):
            continue
        yield m


def load_lexicon(path=LEX):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _cp(spec):
    """'U+200B' -> '\\u200b';  'U+E0000-U+E007F' -> (start, end)."""
    if "-" in spec:
        a, b = spec.split("-")
        return (int(a[2:], 16), int(b[2:], 16))
    return int(spec[2:], 16)


def protect_urls(text):
    """Swap URLs for placeholders so no pass rewrites inside a link."""
    found = []

    def stash(m):
        found.append(m.group(0))
        return f"\x00URL{len(found) - 1}\x00"

    return URL_RE.sub(stash, text), found


def restore_urls(text, found):
    for i, url in enumerate(found):
        text = text.replace(f"\x00URL{i}\x00", url)
    return text


def pass_invisible(text, lex):
    """Delete or space-normalise invisible characters. Returns (text, hits)."""
    rules = []
    for entry in lex["invisible"]:
        cp = _cp(entry["cp"])
        lo, hi = cp if isinstance(cp, tuple) else (cp, cp)
        rules.append((entry, lo, hi))
    keep = keep_invisible(text)
    counts, out = {}, []
    for i, c in enumerate(text):
        o = ord(c)
        rule = next((r for r in rules if r[1] <= o <= r[2]), None)
        # Any other Cf (format) character is invisible by definition.
        if i in keep or (rule is None and unicodedata.category(c) != "Cf"):
            out.append(c)
            continue
        key = rule[0]["cp"] if rule else None
        counts[key] = counts.get(key, 0) + 1
        out.append(" " if rule and rule[0]["action"] != "delete" else "")
    hits = [{"name": e["cp"] + " " + e["name"], "count": counts[e["cp"]], "action": e["action"]}
            for e, _, _ in rules if e["cp"] in counts]
    if None in counts:
        hits.append({"name": "other invisible format chars", "count": counts[None],
                     "action": "delete"})
    return "".join(out), hits


def pass_typographic(text, lex):
    hits = []
    for entry in lex["typographic"]:
        ch = entry["from"]
        n = text.count(ch)
        if not n:
            continue
        hits.append({"name": f"{ch} {entry['name']}", "count": n, "to": entry["to"].strip() or "(space)"})
        if ch == "—":
            # " word — word " and "word—word" both collapse to a comma + space.
            # Line breaks stay where they are: a dash that ends a line becomes
            # a comma there, and one that opens a line just goes.
            text = re.sub(r"[ \t]*—[ \t]*(?=\n|$)", ",", text)
            text = re.sub(r"(?m)^([ \t]*)—[ \t]*", r"\1", text)
            text = re.sub(r"[ \t]*—[ \t]*", ", ", text)
        elif ch == "–":
            text = re.sub(r"[ \t]*–[ \t]*(?=\d)", "-", text)    # 5–10  -> 5-10
            text = re.sub(r"[ \t]+–[ \t]*(?=\n|$)", ",", text)  # used as em dash
            text = re.sub(r"[ \t]+–[ \t]+", ", ", text)
            text = text.replace("–", "-")
        else:
            text = text.replace(ch, entry["to"])
    # A comma inserted before existing punctuation reads wrong. Commas the
    # writer put at the end of a line are theirs: scripts break mid-sentence.
    if any(h["name"][0] in "—–" for h in hits):
        text = re.sub(r",[ \t]*([,.;:!?])", r"\1", text)
    return text, hits


def _match_case(src, repl):
    if not repl:
        return repl
    if src.isupper() and len(src) > 1:
        return repl.upper()
    if src[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def pass_lexical(text, lex):
    """Replace slop words and phrases. Longest first so phrases win."""
    hits = []
    entries = sorted(lex["phrases"] + lex["words"],
                     key=lambda e: len(e["find"]), reverse=True)
    for entry in entries:
        # A deleted opener takes its own comma or colon with it, or it
        # leaves "But, that's" and "hooks.: right now" behind.
        found = list(lex_finditer(entry, text, eat_punct=not entry["replace"]))
        if not found:
            continue
        hits.append({"find": entry["find"], "replace": entry["replace"] or "(deleted)",
                     "count": len(found), "family": entry["family"]})
        pieces, last = [], 0
        for m in found:
            pieces.append(text[last:m.start()])
            pieces.append(_match_case(m.group(0), entry["replace"]))
            last = m.end()
        pieces.append(text[last:])
        text = "".join(pieces)
    return text, hits


def tidy(text):
    """Clean up after deletions and dashes.

    Deleting a whole clause leaves orphaned punctuation behind ("system. ." or
    a line that now opens on a comma), and that reads worse than the slop did.
    It only runs when something was deleted or a dash replaced, so a draft
    with nothing to strip comes back exactly as it went in.
    """
    text = text.replace("...", "\x00ELL\x00")          # protect real ellipses
    text = re.sub(r"(?<=\S)[ \t]{2,}", " ", text)
    text = re.sub(r"(?m)^[ \t]*(?:[,.;:]+[ \t]*)+", "", text)
    text = re.sub(r"(?m)^[ \t](?=\S)", "", text)       # one space left by a deletion.
                                                      # Deeper indents are deliberate.
    text = re.sub(r"[ \t]+([,.;:!?])", r"\1", text)
    text = re.sub(r",[ \t]*([,.;:!?])", r"\1", text)   # an em dash became a comma,
                                                      # then the clause after it went
    # Deleting the clause after a conjunction strands it: "hiring is broken,
    # and we've all been there." becomes "hiring is broken, and." Drop it.
    text = re.sub(r",?[ \t]+(?:and|but|or|so|because)[ \t]*([.!?])", r"\1", text,
                  flags=re.IGNORECASE)
    text = re.sub(r"\.[ \t]*\.+", ".", text)
    text = re.sub(r"([!?])[ \t]*\.", r"\1", text)
    text = text.replace("\x00ELL\x00", "...")
    text = re.sub(r"(?m)^[ \t]+$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # An em dash that became a comma, followed by a sentence connective, leaves
    # a splice ("is important, also, it's proof"). Promote it to a full stop.
    text = re.sub(r",\s*(also|so|still|basically|in the end)\s*,\s*",
                  lambda m: ". " + m.group(1)[0].upper() + m.group(1)[1:] + ", ", text)
    return text


def spoken(text):
    """Lines broken mid-sentence, read as the one sentence they are.

    Scripts are written one beat per line. A line that ends on a comma, or on
    no punctuation with the next line carrying on in lower case, is one
    sentence: scoring every beat as its own sentence makes any script look
    machine-even.
    """
    out = []
    for line in text.split("\n"):
        prev = out[-1].rstrip() if out else ""
        nxt = line.lstrip()
        if prev and nxt and (prev.endswith(",")
                             or (prev[-1] not in ".!?:;" and nxt[0].islower())):
            out[-1] = prev + " " + nxt
        else:
            out.append(line)
    return "\n".join(out)


def scan_structures(text, lex):
    flags = []
    for s in lex["structures"]:
        try:
            pattern = re.compile(s["regex"], re.MULTILINE)
        except re.error:
            continue
        found = pattern.findall(text)
        if found:
            flags.append({"name": s["name"], "count": len(found), "fix": s["fix"]})
    # Sentence-length uniformity is structural too.
    lens = [len(s.split()) for s in SENT_RE.findall(spoken(text)) if len(s.split()) > 2]
    if len(lens) >= 4:
        mean = sum(lens) / len(lens)
        var = sum((n - mean) ** 2 for n in lens) / len(lens)
        cv = (var ** 0.5) / mean if mean else 0
        if cv < 0.35:
            flags.append({
                "name": f"Uniform sentence length (variation {cv:.2f})",
                "count": len(lens),
                "fix": "Break one sentence in half. Let another run long. Machines write even.",
            })
    return flags


def restore_capitals(original, text):
    """Deleting an opener leaves the next word lower case.

    Only fix it for writers who capitalise their sentences in the first place:
    a deliberately lower-case voice is a style, not an artefact, and shouting
    over it would be exactly the kind of thing this script exists to stop.
    """
    starts = re.findall(r"(?:^|[.!?]\s+|\n)\s*([A-Za-z])", original)
    if not starts or sum(1 for c in starts if c.isupper()) * 2 < len(starts):
        return text
    # A line break only starts a sentence for writers who open every line with
    # a capital. A script written one beat per line breaks mid-sentence ("and
    # Claude turns them into scripts"), and capitalising there rewrites it.
    line_starts = re.findall(r"(?m)^[ \t]*([A-Za-z])", original)
    after_break = r"|(?<=\n)" if all(c.isupper() for c in line_starts) else ""
    return re.sub(r"(?:^|(?<=[.!?] )|(?<=[.!?]\n)" + after_break + r")\s*([a-z])(?![A-Z])",
                  lambda m: m.group(0)[:-1] + m.group(1).upper(), text)


def humanize(text, lex):
    raw_for_case = text
    text, urls = protect_urls(text)
    text, inv = pass_invisible(text, lex)
    text, typo = pass_typographic(text, lex)
    text, lexi = pass_lexical(text, lex)
    dashed = any(h["name"][0] in "—–" for h in typo)
    deleted = any(h["replace"] == "(deleted)" for h in lexi)
    if dashed or deleted:
        text = tidy(text)
    if deleted:
        text = restore_capitals(raw_for_case, text)
    text = restore_urls(text, urls)
    before = raw_for_case.strip().split("\n")
    after = text.strip().split("\n")
    changed = sum(1 for a, b in zip(before, after) if a.rstrip() != b.rstrip())
    return text.strip() + "\n", {
        "invisible": inv,
        "typographic": typo,
        "lexical": lexi,
        "structures": scan_structures(text, lex),
        "lines": {"changed": changed + abs(len(before) - len(after)),
                  "total": len(before)},
    }


def render_report(report, out=sys.stderr):
    def head(title):
        print(f"\n{title}\n" + "-" * len(title), file=out)

    total = sum(h["count"] for h in report["invisible"]) \
        + sum(h["count"] for h in report["typographic"]) \
        + sum(h["count"] for h in report["lexical"])

    head("HUMANIZE REPORT")
    tells = len(report["structures"])
    print(f"{total} machine artefact{'' if total == 1 else 's'} removed, "
          f"{tells} structural tell{'' if tells == 1 else 's'} flagged for rewrite", file=out)
    lines = report.get("lines")
    if lines:
        print(f"{lines['changed']} of {lines['total']} line{'' if lines['total'] == 1 else 's'} "
              "changed", file=out)

    if report["invisible"]:
        head("1. INVISIBLE CHARACTERS")
        for h in report["invisible"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['action']}", file=out)
    if report["typographic"]:
        head("2. TYPOGRAPHY")
        for h in report["typographic"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['to']}", file=out)
    if report["lexical"]:
        head("3. SLOP LEXICON")
        for h in report["lexical"]:
            print(f"  {h['count']:>3}x  {h['find']}  -> {h['replace']}   [{h['family']}]", file=out)
    if report["structures"]:
        head("4. STRUCTURAL TELLS  (not auto-fixed - rewrite these yourself)")
        for h in report["structures"]:
            print(f"  {h['count']:>3}x  {h['name']}\n        {h['fix']}", file=out)
    if not any(report[k] for k in ("invisible", "typographic", "lexical", "structures")):
        head("CLEAN")
        print("  Nothing to strip.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Strip the machine fingerprint out of a draft.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("-o", "--out", help="write cleaned text here instead of stdout")
    ap.add_argument("--report", action="store_true", help="print what changed, to stderr")
    ap.add_argument("--json", action="store_true", help="emit {text, report} as JSON")
    ap.add_argument("--lexicon", default=LEX, help="path to slop.json")
    args = ap.parse_args()
    utf8_stdio()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    lex = load_lexicon(args.lexicon)
    clean, report = humanize(raw, lex)

    if args.json:
        print(json.dumps({"text": clean, "report": report}, indent=2, ensure_ascii=False))
        return
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(clean)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(clean)
    if args.report:
        render_report(report)


if __name__ == "__main__":
    main()
