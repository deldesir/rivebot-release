"""An accent or a small typo away from a literal trigger is still that trigger."""

from rivescript import RiveScript

from rivebot import fuzzy

BRAIN = """
+ (status|estati)
- STATUS

+ show [my] talks
- TALKS

+ kijan sa mache
- HELP

+ fèmen *
- CLOSE <star>

+ paramèt
- SETTINGS
"""


def _engine():
    rs = RiveScript(utf8=True)
    rs.stream(BRAIN)
    rs.sort_replies()
    fuzzy.forget()
    return rs


def test_fold_and_expand():
    assert fuzzy.fold("Paramèt!") == "paramet"
    assert fuzzy.expand("(status|estati)") == ["status", "estati"]
    assert fuzzy.expand("show [my] talks") == ["show my talks", "show talks"]
    assert fuzzy.expand("fèmen *") == []                       # arguments cannot be guessed


def test_accents_typos_and_misses():
    rs = _engine()
    assert fuzzy.best(rs, "estatí") == "estati"
    assert fuzzy.best(rs, "paramet") == "paramèt"
    assert fuzzy.best(rs, "show my talk") == "show my talks"
    assert fuzzy.best(rs, "kijan sa mach") == "kijan sa mache"
    assert fuzzy.best(rs, "bonjou kijan w ye") is None
    assert fuzzy.best(rs, "sta") is None                        # too short to repair
    assert fuzzy.best(rs, "fèmen 12") is None                   # a wildcard trigger is never guessed


def test_the_replay_answers_like_the_exact_trigger():
    rs = _engine()
    assert rs.reply("u", "paramèt") == "SETTINGS"
    alt = fuzzy.best(rs, "paramet")
    assert rs.reply("u", alt) == "SETTINGS"
