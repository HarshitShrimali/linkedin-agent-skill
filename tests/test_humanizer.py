"""Regression tests for the humanizer: python3 -m unittest discover tests

No dependencies. Each test is a case that went wrong in a real run.
"""

import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "skills", "li-human")
sys.path.insert(0, TOOLS)

import detect  # noqa: E402
import humanize  # noqa: E402

LEX = humanize.load_lexicon()


def clean(text):
    return humanize.humanize(text, LEX)[0].rstrip("\n")


def score(text):
    return detect.run(text, LEX)


SLOP = ("In today’s fast-paced world, we must leverage AI to delve into new "
        "opportunities​ — it’s not just a tool, it’s a revolution.\n\n"
        "The result?\n\nOur robust, seamless, and innovative platform is a testament "
        "to our team’s meticulous work. Moreover, it will unlock transformative value.\n\n"
        "What are your thoughts?\n\n#AI #Innovation #Leadership #Growth #Tech #Future\n")

HUMAN = ("Writing a proposal used to take me 5 hours. It now takes 20 minutes.\n\n"
         "Not because I got faster. I stopped writing them.\n\n"
         "Last March we lost a $40k deal to a team that sent a one-page PDF two days "
         "before us. Two days! I'd spent the whole week on formatting.\n\n"
         "So I built a template with Sarah, our ops lead, in a weekend. Pricing goes "
         "on its own page. The scope is 6 bullets, max.\n\n"
         "We've sent 31 since. Won 11.\n\n"
         "What's the slowest doc in your sales process right now?\n")


class Baseline(unittest.TestCase):
    def test_human_post_is_untouched_and_passes(self):
        self.assertEqual(clean(HUMAN), HUMAN.rstrip("\n"))
        self.assertEqual(score(HUMAN)[2], "PASS")

    def test_slop_is_flagged_and_improves(self):
        before = score(SLOP)
        after = score(clean(SLOP))
        self.assertEqual(before[2], "FLAGGED")
        self.assertGreater(after[1], before[1] + 15)

    def test_zero_width_space_still_stripped(self):
        self.assertEqual(clean("a​b c⁠d"), "ab cd")


class Emoji(unittest.TestCase):
    CASES = [
        "\U0001F469‍\U0001F4BB",                          # woman technologist
        "\U0001F468‍\U0001F469‍\U0001F467",          # family
        "\U0001F3F3️‍\U0001F308",                    # rainbow flag
        "\U0001F3C3\U0001F3FD‍♀️",              # woman running, skin tone
        "\U0001F3F4\U000E0067\U000E0062\U000E0073\U000E0063\U000E0074\U000E007F",  # Scotland
    ]

    def test_emoji_sequences_survive(self):
        for e in self.CASES:
            self.assertEqual(clean(f"Proud of the team {e} today."), f"Proud of the team {e} today.")

    def test_emoji_joiners_do_not_hurt_fingerprint(self):
        text = " ".join(f"Line {i} {e}." for i, e in enumerate(self.CASES))
        self.assertEqual(detect.check_fingerprint(text)[0], 100.0)

    def test_stray_tag_characters_still_stripped(self):
        self.assertEqual(clean("hi\U000E0041\U000E0042 there"), "hi there")


class Scripts(unittest.TestCase):
    def test_hindi_non_joiner_kept(self):
        word = "काम‌करना"
        self.assertEqual(clean(word), word)

    def test_persian_non_joiner_kept(self):
        word = "می‌خواهم"
        self.assertEqual(clean(word), word)

    def test_french_no_break_spaces_kept(self):
        text = "Il a dit « bonjour ». Vraiment ?"
        self.assertEqual(clean(text), text)

    def test_stray_direction_marks_stripped_from_english(self):
        for mark in ("‎", "‏", "؜"):
            self.assertEqual(clean(f"We shipped{mark} it."), "We shipped it.")

    def test_direction_marks_kept_in_rtl_text(self):
        text = "שלום‏ 2024"
        self.assertEqual(clean(text), text)

    def test_stray_no_break_space_becomes_space(self):
        self.assertEqual(clean("we shipped it"), "we shipped it")


class Lexicon(unittest.TestCase):
    def test_guarded_terms_left_alone(self):
        for text in ("Map the customer journey first.",
                     "I shoot landscape photography.",
                     "The nurse checked his vital signs.",
                     "Thanks Dan, you're welcome to join.",
                     "Buckle the safety harness.",
                     "We fostered kids for 3 years.",
                     "Unlock your phone and open the app.",
                     "The marine ecosystem recovered."):
            self.assertEqual(clean(text), text, text)

    def test_unguarded_uses_still_swapped(self):
        self.assertEqual(clean("Our journey started in 2019."), "Our process started in 2019.")
        self.assertEqual(clean("This is vital."), "This is important.")
        self.assertEqual(clean("Thanks Dan. You're welcome."), "Thanks Dan.")

    def test_inflections(self):
        self.assertEqual(clean("We leveraged it and streamlined the rest."),
                         "We used it and simplified the rest.")

    def test_closer_ending_in_question_mark(self):
        self.assertEqual(clean("We shipped it.\n\nWhat are your thoughts?"), "We shipped it.")
        found = detect.check_slop("We shipped it. What are your thoughts?", LEX)[1]
        self.assertIn("what are your thoughts?", found)

    def test_deleted_clause_does_not_strand_conjunction(self):
        self.assertEqual(clean("Hiring is broken — and we’ve all been there."),
                         "Hiring is broken.")

    def test_conjunction_kept_when_nothing_deleted(self):
        # tidy() only runs after a deletion or a dash, and a real "and" stays.
        self.assertEqual(clean("Salt and pepper. Bread and butter."),
                         "Salt and pepper. Bread and butter.")

    def test_guards_are_valid_regex(self):
        for e in LEX["words"] + LEX["phrases"]:
            list(humanize.lex_finditer(e, "test text"))


class Structures(unittest.TestCase):
    def test_hashtags_one_per_line_are_a_wall(self):
        report = humanize.humanize("Post.\n\n#AI\n#Growth\n#Sales\n#B2B\n#Startups\n", LEX)[1]
        self.assertIn("Hashtag wall (5+)", [s["name"] for s in report["structures"]])

    def test_three_hashtags_are_fine(self):
        report = humanize.humanize("Post.\n\n#AI #Growth #Sales\n", LEX)[1]
        self.assertNotIn("Hashtag wall (5+)", [s["name"] for s in report["structures"]])


class Bold(unittest.TestCase):
    def test_unicode_bold_is_read_as_letters(self):
        bold = "\U0001D5DC \U0001D5F9\U0001D5FC\U0001D600\U0001D601"  # "I lost" in sans bold
        self.assertIn("I lost", detect.plain(bold))


class Cli(unittest.TestCase):
    """The scripts as the skill runs them, with a legacy console encoding."""

    def run_tool(self, *args, stdin):
        env = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
        return subprocess.run([sys.executable, *args], input=stdin.encode("utf-8"),
                              capture_output=True, env=env, cwd=ROOT)

    def test_humanize_prints_emoji_without_crashing(self):
        r = self.run_tool(os.path.join(TOOLS, "humanize.py"), "-", "--report",
                          stdin="Shipped it \U0001F469‍\U0001F4BB — finally.\n")
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        self.assertIn("\U0001F469‍\U0001F4BB", r.stdout.decode("utf-8"))

    def test_detect_runs_from_any_folder_in_isolated_mode(self):
        r = self.run_tool("-I", os.path.join(TOOLS, "detect.py"), "-", "--json", stdin=HUMAN)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        self.assertEqual(json.loads(r.stdout)["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
