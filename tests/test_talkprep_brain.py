"""The TalkPrep brain speaks the loop: every verb of the loop, in English and in Kreyòl, resolves
to a macro the whitelist knows; the help lists the loop in order; nothing writes for the speaker
any more; and no topic stands between a person and a verb."""
import glob
import re
from pathlib import Path

from rivescript import RiveScript

from rivebot import macro_bridge

BRAINS = Path(__file__).resolve().parents[1] / "data" / "brains"
BRAIN = BRAINS / "talkprep.rive"

# The twelve verbs of the loop (D-012) and the tool each resolves to.
LOOP = {
    "prepare_talk": ("prepare talk 75 for 2026-12-27", "prepare diskou 75 pou 2026-12-27"),
    "select_active_talk": ("use talk 75", "itilize diskou 75"),
    "set_golden_thread": ("set golden thread faith walks first", "mete fil wouj lafwa mache anvan"),
    "set_focus": ("set focus 8 12", "leson 8 12"),
    "draft_section": ("draft section 1 who here has walked in the dark", "ekri seksyon 1 ki moun ki te mache nan fènwa"),
    "challenge_section": ("challenge section 1", "defi seksyon 1"),
    "answer_challenge": ("answer 2 because the room has", "repons 2 paske sal la te wè l"),
    "model_section": ("model section 1", "modèl seksyon 1"),
    "evaluate_talk": ("evaluate talk", "evalye diskou"),
    "rehearsal_cue": ("rehearsal", "repete"),
    "self_rate": ("run yes no", "fin repete wi non"),
    "export_talk_summary": ("export", "ekspòte"),
    "debrief_talk": ("debrief the question worked | the last minute ran | slow the last minute", "bilan kesyon an te mache | dènye minit la te kouri | ralanti dènye minit la"),
    "mark_mastered": ("mark mastered 8", "metrize 8"),
    "my_progress": ("my progress", "pwogrè m"),
}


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
    for tool in macro_bridge.ALLOWED_MACROS:  # as the engine does: every whitelisted macro is an object
        rs._objlangs[tool] = "python"
    for f in sorted(glob.glob(str(BRAINS / "_shared" / "*.rive"))) + sorted(glob.glob(str(BRAINS / "_common" / "*.rive"))):
        rs.load_file(f)
    rs.load_file(str(BRAIN))
    rs.sort_replies()
    return rs, spy


def test_every_verb_of_the_loop_resolves_to_its_tool_in_both_languages():
    rs, spy = _engine()
    for tool, lines in LOOP.items():
        for line in lines:
            spy.calls.clear()
            rs.reply("u", line)
            assert spy.calls and spy.calls[0][0] == tool, (line, spy.calls)


def test_the_arguments_reach_the_tool_in_order():
    rs, spy = _engine()
    rs.reply("u", "prepare talk 75 for 2026-12-27")
    assert spy.calls[-1] == ("prepare_talk", ["75", "2026-12-27"])
    rs.reply("u", "draft section 2 abraham left with no map")
    assert spy.calls[-1] == ("draft_section", ["2", "abraham", "left", "with", "no", "map"])
    rs.reply("u", "answer 2 because the room has")
    assert spy.calls[-1][1][:2] == ["-", "2"]  # the part is the one last challenged
    rs.reply("u", "answer section 1 2 because the room has")
    assert spy.calls[-1][1][:3] == ["1", "2", "because"]
    rs.reply("u", "set focus 8-45 14")
    assert spy.calls[-1] == ("set_focus", ["8-45", "14"])


def test_every_call_in_the_brain_is_whitelisted_and_nothing_writes_for_the_speaker():
    text = BRAIN.read_text(encoding="utf-8")
    called = set(re.findall(r"<call>(\w+)", text))
    assert called <= set(macro_bridge.ALLOWED_MACROS), called - set(macro_bridge.ALLOWED_MACROS)
    assert set(LOOP) <= called
    assert "develop_section" not in called and "develop_section" not in macro_bridge.ALLOWED_MACROS
    assert not re.search(r"\(write\|ekri\).*\n.*develop", text)


def test_help_lists_the_loop_in_order_in_both_languages():
    rs, _ = _engine()
    rs.set_uservar("u", "lang", "en")
    en = rs.reply("u", "help")
    order = ["prepare talk", "golden thread", "set focus", "draft section", "challenge section", "answer",
             "evaluate talk", "rehearsal", "run yes no", "export", "model section", "debrief", "mark mastered", "my progress"]
    positions = [en.index(word) for word in order]
    assert positions == sorted(positions), en
    assert "Gid" in en
    rs.set_uservar("u", "lang", "ht")
    ht = rs.reply("u", "ede")
    for word in ("prepare diskou", "fil wouj", "leson", "defi seksyon", "repons", "evalye", "repete", "fin repete", "ekspòte",
                 "modèl seksyon", "bilan", "metrize", "pwogrè m"):
        assert word in ht, word


def test_no_stage_topics_and_no_stage_code():
    text = BRAIN.read_text(encoding="utf-8")
    assert "stage_" not in text
    assert not hasattr(macro_bridge, "STAGE_TRANSITIONS")
    import rivebot.main as main
    assert not hasattr(main, "SetTopicRequest")
