"""The shop persona (the retail line's door on a box) has a brain of its own: the verbs from
_common/retail.rive match under it, it answers help and identity, and it has no catch-all,
so what it does not know falls through to the bridge's session word."""
import glob
from pathlib import Path

from rivescript import RiveScript

BRAINS = Path(__file__).resolve().parents[1] / "data" / "brains"


def _engine():
    rs = RiveScript(utf8=True)
    for f in sorted(glob.glob(str(BRAINS / "_shared" / "*.rive"))) + sorted(glob.glob(str(BRAINS / "_common" / "*.rive"))):
        rs.load_file(f)
    rs.load_file(str(BRAINS / "shop.rive"))
    rs.sort_replies()
    return rs


def _kind(reply):
    if "Object Not Found" in reply:
        return "macro"      # a <call> without the macro handler: the verb matched
    if "No Reply" in reply:
        return "none"
    return reply


def test_the_verbs_match_under_the_shop_persona():
    rs = _engine()
    for line in ("dèt", "det", "kès", "stòk savon", "stock of soap", "low stock", "vant", "top items"):
        assert _kind(rs.reply("u", line)) == "macro", line


def test_help_and_identity_in_the_three_languages():
    rs = _engine()
    assert "vant" in rs.reply("u", "ede")
    rs.set_uservar("u", "lang", "fr")
    assert "ventes" in rs.reply("u", "aide")
    rs.set_uservar("u", "lang", "en")
    assert "sales" in rs.reply("u", "help")
    assert "assistant" in rs.reply("u", "who are you")


def test_no_catch_all():
    rs = _engine()
    assert _kind(rs.reply("u", "blabla zzz qwerty")) == "none"
