# The LinkedIn agent skill

Connect Claude to your LinkedIn. Eleven free Claude skills, each doing a
different job on your account:

- **Posts** off 21 proven hook formulas, in your voice.
- **Comments** on other people's posts.
- **Replies**: handles the comments under yours, sorted by which ones matter.
- A **profile optimizer**: scores your profile out of 100 and rewrites what lost
  points.
- A **weekly plan**: what to post, when to post it, and who to engage with.
- **The humanizer**: kills the em dashes and the words that sound like AI,
  strips the invisible characters AI text carries (the "watermark" people talk
  about), and scores your post on five AI-detection checks before you see it.

Free, MIT. No signup, no API key, nothing to connect. **Nothing gets posted
until you say yes.** These skills write. You post.

Built on [Jake Schincariol's linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill),
which did the hard work. This copy keeps his 11 skills and tools and adds a
one-line install and a few fixes ([what's different](#whats-different-in-this-copy)).

## Install in 30 seconds
1. Open the **Claude desktop app** and click **Code**. Under the message box,
   keep **Local** picked and choose a folder.
2. Paste this link and say **install this skill**:

```
https://github.com/maverickmaltin/linkedin-agent-skill
install this skill
```

3. Start a new Code chat and try it: *write me a LinkedIn post about* and one
   idea.

You need a paid Claude plan (Pro or higher), because the Code tab isn't on the
Free plan. It has to be **Code**: pasting the link into a normal chat doesn't
install anything.

### What "install this skill" does

It puts the 11 skill folders in `~/.claude/skills/`, where Claude Code finds
personal skills in every session. On a Mac, Linux, or Windows with Git Bash,
that's one command:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/maverickmaltin/linkedin-agent-skill/archive/refs/heads/main.tar.gz | tar -xz && cp -R linkedin-agent-skill-main/skills/li-* . && rm -rf linkedin-agent-skill-main && ls -d li-*
```

It downloads this repo, copies the 11 `skills/li-*` folders across, deletes the
download and lists what's installed: `li-audit` to `li-repurpose`. Cloning the
repo and copying the same folders does the same thing. `templates/voice.md`
stays where it is: the skills write your own voice file from your posts the
first time.

After installing:

- **New skills show up in a new Code chat.** If typing `/li-` shows nothing,
  start one, or type `/reload-skills`.
- **Python 3 runs the humanizer's scores.** Check with `python3 --version`. On
  a Mac, if it's missing, a box from Apple offers to install it for free. On
  Windows, `python3` is often a Microsoft Store placeholder that says "Python
  was not found": check with `py -3 --version` instead, and if that fails too,
  install Python from python.org. The skill falls back to `py -3` by itself.

To remove it all: `rm -rf ~/.claude/skills/li-* ~/.claude/linkedin` (the second
folder holds your voice file and log).

### Other ways to install

- **As a plugin**, inside Claude Code: `/plugin marketplace add maverickmaltin/linkedin-agent-skill`,
  then `/plugin install linkedin-agent@linkedin-agent-skill`. Plugin commands
  get a prefix: `/linkedin-agent:li-post`.
- **For one project only:** copy the `skills/li-*` folders into that project's
  `.claude/skills/` instead.
- **No Claude Code?** Paste any single `SKILL.md` at the top of a chat and it
  runs as a mode. You lose the two Python tools, which is most of the point of
  `/li-human`.

## Try these first

| Say this | What you get |
| --- | --- |
| `/li-post` + one idea | Three hooks from 21 formulas, one full draft, humanized and scored before you see it |
| *Plan my week on LinkedIn* | What to post each day, when, and the 10 people to engage with |
| *Rewrite my LinkedIn profile* + your headline and About | A score out of 100 and the rewrites, fix-first |
| `/li-comment` + a post you pasted | Comment options on someone else's post, never "Great post!" |
| `/li-reply` + the comments on your post | Every comment sorted, replies written in the order that matters |
| `/li-human` + any draft | The cleaned post, every change it made, and its five scores |

The first time, a skill asks for three of your own posts and writes
`~/.claude/linkedin/voice.md` from them. Every skill reads that file, so
everything after sounds like you. You can also fill in
[`templates/voice.md`](templates/voice.md) yourself.

## The eleven

| command | what it does |
| --- | --- |
| `/li-post` | One idea into a post. Three hook options from [21 formulas](skills/li-post/hooks.json), one full draft, humanized before you see it. |
| `/li-comment` | Comments on other people's posts. Nine types, picked by what the post actually is. Never "Great post!". |
| `/li-reply` | Handles the replies under your own post. Sorts every comment into lead / substance / peer / support / noise, then writes in that order. |
| `/li-profile` | The profile optimizer. Scores your profile against a [12-part rubric](skills/li-profile/rubric.json) out of 100, then rewrites in fix-first order. |
| `/li-plan` | Plans your week: what to post, when to post it, and the 10 people to engage with. Writes `~/.claude/linkedin/plan.md`. |
| `/li-human` | **The humanizer.** Kills the em dashes and AI-sounding words, strips the invisible characters, scores the post on five AI-detection checks. See below. |
| `/li-carousel` | Document posts. Slide-by-slide copy, the cover that earns the swipe, and the PDF to upload. |
| `/li-repurpose` | One video, newsletter or transcript into a week of posts that each stand alone. |
| `/li-dm` | The 200-character invite note, the first message, and the two follow-ups. Two. |
| `/li-inbox` | Triages the inbox into lead / recruiter / peer / ask / spam, and tells you which tell gave the sequence away. |
| `/li-audit` | Post-mortem on what you have already published. Ranks by engagement rate and reach multiple, not impressions. |

## The humanizer (`/li-human`)

`/li-human` ships two Python scripts with no dependencies. They run on your
machine, on your text, and nothing is uploaded. Claude runs them for you; to
run one by hand, use the paths below from the repo folder.

```bash
python3 skills/li-human/humanize.py draft.txt --report # clean it, show every change
python3 skills/li-human/detect.py draft.txt            # score it, five checks
python3 skills/li-human/detect.py before.txt after.txt # prove the delta
```

**What comes out automatically:**

- **Invisible characters.** Zero-width spaces and joiners, word joiners, soft
  hyphens, byte-order marks, Unicode tag characters, non-breaking and narrow
  spaces. Your keyboard does not make these. They survive copy-paste and they
  are invisible in every editor you own.
- **Typography.** Em dash to comma, en dash to hyphen, curly quotes to
  straight, ellipsis to three dots.
- **The lexicon.** 143 stock words and phrases with plain-English
  replacements - delve, leverage, robust, seamless, crucial, testament to, "in
  today's fast-paced world", "let that sink in" - with capitalisation preserved
  and URLs untouched. It lives in
  [`slop.json`](skills/li-human/slop.json) and it is meant to be edited.

**What gets flagged instead of fixed:** "It's not just X, it's Y", rule-of-three
triads, one-word rhetorical questions, hashtag walls, reflex engagement bait,
uniform sentence length. Changing the shape of a sentence needs judgement, so
those are handed back for a rewrite rather than mangled by a regex.

**The five checks**, scored 0-100, higher is more human:

| check | what it measures |
| --- | --- |
| BURSTINESS | sentence-length variation. Models write even. |
| SPECIFICITY | numbers, names and concrete markers per 100 words |
| SLOP DENSITY | lexicon hits per 100 words |
| FINGERPRINT | invisible characters, em dashes, curly quotes per 1,000 |
| VOICE | contractions, person, structural tells |

The verdict weights the mean at 60% and the **weakest single check** at 40%,
because a detector only needs one signal to fire.

Run against a deliberately terrible draft:

```
  BURSTINESS    ##################......  73.0
  SPECIFICITY   ######################## 100.0
  SLOP DENSITY  ........................   0.0    19 stock terms, 24.1 per 100 words
  FINGERPRINT   ........................   0.0    1 invisible, 1 em dash, 3 curly quote
  VOICE         ########................  33.3    3 structural tells
  ------------------------------------------------------------
  HUMAN SCORE   ######..................  24.8   FLAGGED
```

After `humanize.py`, with the flagged structures still unrewritten:

```
  HUMAN SCORE   #################.......  69.7   REVIEW    (+44.9)
```

The last stretch to PASS is the part the script deliberately leaves to you.

## The fine print, which is the honest part

**These skills do not post to LinkedIn, and they should not.** There is no
official API for posting to a personal profile without an approved partner
app, and automating the site with a browser or a third-party tool violates
[LinkedIn's User Agreement](https://www.linkedin.com/legal/user-agreement) and
gets accounts restricted. So every skill here ends the same way: a copy-ready
block, and you paste it. That is not a limitation bolted on afterwards, it is
the design. It is also why the approval gate is real rather than a setting.

**The five checks are local heuristics, not detector APIs.** They are modelled
on the signals public detectors key on, and they run entirely on your machine.
They are not GPTZero, Originality, Copyleaks, Winston or Turnitin, they do not
call those services, and they cannot promise those verdicts. Fixing what they
measure tends to move those numbers, because they are measuring the same
underlying things. That is the whole claim. Nobody can honestly sell you
"undetectable", and anybody who does is selling you something.

**The invisible-character pass is real and it is narrow.** It removes the
zero-width and format characters that end up in generated text and survive a
copy-paste. That is a genuine, checkable fingerprint. It is not a claim about
defeating a cryptographic watermarking scheme, and this repo does not make
one.

**Nothing here fabricates.** No invented metrics, clients or outcomes go under
your name. If a draft needs a number you have not given, it comes back with
`{{your number}}` in it and a flag, every time.

## Files

```
skills/li-post/hooks.json        21 hook formulas: template, example, what it is for, how it gets ruined
skills/li-human/slop.json        the lexicon: 143 terms, 17 invisible classes, 11 structural tells
skills/li-human/humanize.py      the three cleaning passes
skills/li-human/detect.py        the five-check panel
skills/li-profile/rubric.json    the 100-point profile score
templates/voice.md               your voice profile. Fill this in first.
```

## What's different in this copy

Everything above is Jake's work. Changes in this copy, Dec 2026:

- **One-line install from the Code tab.** Paste the link and say "install this
  skill". It works on a fresh setup (creates `~/.claude/skills` if it's missing)
  and doesn't need git.
- **Fixes:** the humanizer's Python tools are found from any folder
  (`${CLAUDE_SKILL_DIR}`), dollar amounts in the skills no longer get garbled by
  Claude Code's argument substitution, and `/li-post` no longer promises the
  link-in-the-first-comment trick.
- **The humanizer says when its score misleads:** very short text like a
  one-line comment, and words a post names on purpose.
- **Humanizer fixes from a real run:** curly apostrophes no longer hide AI
  phrases or contractions from the score, "delve into" counts once instead of
  twice, spelled-out numbers ("five times") count as specifics like digits do,
  and deleting a phrase no longer leaves stray punctuation behind ("But,
  that's").
- **Fixes from a second run:** the humanizer no longer drops the comma at the
  end of a line or capitalises a line that carries on a sentence, and it now
  says how many lines it changed. Names like ChatGPT, GitHub and LinkedIn
  count as specifics (hashtags don't).
- **Fixes from a full test pass:**
  - The humanizer no longer crashes on Windows when it prints emoji, and the
    skill falls back to `py -3` where `python3` is a Store placeholder.
  - Emoji built with joiners (👩‍💻, family emoji, the Scotland flag) stay in
    one piece, and so do Hindi, Arabic and Persian words and French no-break
    spaces.
  - Lexicon entries can carry context guards, so "customer journey", "vital
    signs" and "you're welcome to join" are left alone.
  - Missing verb forms were added ("leveraged", "streamlined" and 28 more).
  - "What are your thoughts?" now matches, and hashtags one per line count as
    a wall.
  - Unicode bold text is scored as the letters it stands for.
  - `/li-dm` reflects the monthly cap on free accounts' invite notes.
  - `tests/test_humanizer.py` covers all of the above:
    `python3 -m unittest discover tests`.

## Credit

Made by Jake Schincariol, [opusjake.ai](https://opusjake.ai). The original is
[github.com/Jakeschincariol/linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill),
and his full write-up is at [opusjake.ai/r/linkedin-agent](https://opusjake.ai/r/linkedin-agent).
This copy is kept by Maverick Maltin ([@mavgpt](https://www.instagram.com/mavgpt/)).
Not affiliated with LinkedIn.

Sibling repo, same idea for Instagram:
[instagram-agent-skill](https://github.com/maverickmaltin/instagram-agent-skill).

## License

MIT, Jake's license, kept as is. Take it, change it, ship it.
