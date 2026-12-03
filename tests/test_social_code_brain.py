"""The Social Code deck's brain: every command reaches its deck tool, every other line reaches the
deck as an answer (so nothing in this persona falls through to a model), every answer the books
name arrives intact, and the brain calls nothing outside the deck."""
import glob
import re
from pathlib import Path

from rivescript import RiveScript

from rivebot import macro_bridge

BRAINS = Path(__file__).resolve().parents[1] / "data" / "brains"
BRAIN = BRAINS / "social-code.rive"
DECK = {"deck_help", "deck_book", "deck_module", "deck_card", "deck_answer", "deck_score"}

COMMANDS = {
    "help": ("deck_help", []), "train": ("deck_help", []), "bonjou": ("deck_help", []),
    "small talk": ("deck_book", ["small-talk"]), "empathy": ("deck_book", ["empathy-lab"]),
    "deep talk": ("deck_book", ["deep-talk"]), "story": ("deck_book", ["story-teller"]),
    "wit": ("deck_book", ["wit-gym"]), "next": ("deck_card", []), "module 3": ("deck_module", ["3"]),
    "score": ("deck_score", []),
}
# Every named answer in the five books' exercises, and the words the shared substitutions give a
# lone letter (the deck reads mwen, te, nou and ou back as M, T, N and W).
ANSWERS = ["1", "2", "A", "act", "advice", "at least", "C", "cheering up", "D", "E", "F", "first", "Free",
           "freeze", "G", "Go to the table", "Greet only", "H", "interrogation", "K", "Kind", "L", "luck",
           "my story", "neither", "Nod", "None", "Nothing", "O", "One line", "ours", "P", "plot", "Q", "R",
           "Remark about the wait", "report", "return", "S", "say it back", "second", "Short repair",
           "takeover", "theirs", "thing", "Thread", "U", "X", "Y", "show"]
SUBSTITUTED = {"M": "mwen", "T": "te", "N": "nou", "W": "ou"}


class _Spy:
    """Stands in for the macro bridge: records the call instead of reaching the gateway."""

    def __init__(self):
        self.calls = []

    def load(self, rs, code):
        pass

    def call(self, rs, name, user, args):
        self.calls.append((name, list(args)))
        return f"[{name}]"


def _engine():
    rs = RiveScript(utf8=True)
    spy = _Spy()
    rs.set_handler("python", spy)
    for tool in macro_bridge.ALLOWED_MACROS:
        rs._objlangs[tool] = "python"
    for f in sorted(glob.glob(str(BRAINS / "_shared" / "*.rive"))) + sorted(glob.glob(str(BRAINS / "_common" / "*.rive"))):
        rs.load_file(f)
    rs.load_file(str(BRAIN))
    rs.sort_replies()
    return rs, spy


def test_every_command_reaches_its_tool():
    rs, spy = _engine()
    for line, call in COMMANDS.items():
        spy.calls.clear()
        rs.reply("u", line)
        assert spy.calls[:1] == [call], (line, spy.calls)


def test_every_answer_the_books_name_reaches_the_deck_intact():
    rs, spy = _engine()
    for answer in ANSWERS:
        spy.calls.clear()
        rs.reply("u", answer)
        assert spy.calls[:1] == [("deck_answer", answer.lower().split())], (answer, spy.calls)
    for letter, word in SUBSTITUTED.items():
        spy.calls.clear()
        rs.reply("u", letter)
        assert spy.calls[:1] == [("deck_answer", [word])], (letter, spy.calls)


def test_any_other_line_is_an_answer_never_a_hand_off():
    rs, spy = _engine()
    for line in ("i would say the bus is late again", "Tell me a story about my day", "what?", "ok"):
        spy.calls.clear()
        out = rs.reply("u", line)
        assert spy.calls and spy.calls[0][0] == "deck_answer", (line, spy.calls)
        assert "noreply" not in out.lower() and out.strip()


def test_the_brain_calls_only_the_deck_and_the_whitelist_knows_it():
    calls = set(re.findall(r"<call>(\w+)", BRAIN.read_text(encoding="utf-8")))
    assert calls == DECK
    assert DECK <= set(macro_bridge.ALLOWED_MACROS) and not DECK & macro_bridge.ADMIN_MACROS
