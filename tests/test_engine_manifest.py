"""The gateway's plugin manifest: fetched once per reload with retries, kept, merged into the
whitelists; a gateway that is not listening yet leaves the brains loadable and the sync pending."""
from rivebot import engine, macro_bridge


class _Resp:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload

    def json(self):
        return self._payload


def _fresh(monkeypatch):
    monkeypatch.setattr(engine, "_PLUGIN_RIVE", None)
    monkeypatch.setattr(engine, "_PLUGINS_SYNCED", False)
    monkeypatch.setattr(macro_bridge, "ALLOWED_MACROS", dict(macro_bridge.ALLOWED_MACROS))
    monkeypatch.setattr(macro_bridge, "ADMIN_MACROS", set(macro_bridge.ADMIN_MACROS))


def _refused(url, timeout, headers):
    raise ConnectionError("refused")


def test_a_gateway_not_listening_is_retried_and_leaves_the_sync_pending(monkeypatch):
    _fresh(monkeypatch)
    calls = []

    def refused(url, timeout, headers):
        calls.append(url)
        raise ConnectionError("refused")

    monkeypatch.setattr(engine.httpx, "get", refused)
    assert engine.sync_plugins(attempts=3, delay=0) is False
    assert len(calls) == 3
    assert not engine.plugins_synced() and engine._PLUGIN_RIVE is None


def test_the_manifest_once_reached_is_kept_and_merged(monkeypatch):
    _fresh(monkeypatch)
    payload = {"plugins": [
        {"name": "macro_weather", "trigger": "weather *", "admin_only": True, "near_miss": ["wether *"]},
        {"name": "macro_quiet"},
    ]}
    monkeypatch.setattr(engine.httpx, "get", lambda url, timeout, headers: _Resp(200, payload))
    assert engine.sync_plugins(attempts=1) is True
    assert engine.plugins_synced()
    rive = engine._PLUGIN_RIVE
    assert "+ weather *" in rive and "+ wether *" in rive
    assert rive.count("<call>macro_weather</call>") == 2
    assert macro_bridge.ALLOWED_MACROS["macro_weather"] == "/v1/tools/macro_weather"
    assert macro_bridge.ALLOWED_MACROS["macro_quiet"] == "/v1/tools/macro_quiet"
    assert "macro_weather" in macro_bridge.ADMIN_MACROS and "macro_quiet" not in macro_bridge.ADMIN_MACROS
    # a later failure keeps what was merged
    monkeypatch.setattr(engine.httpx, "get", lambda url, timeout, headers: _Resp(503, {}))
    assert engine.sync_plugins(attempts=1) is False
    assert engine.plugins_synced() and engine._PLUGIN_RIVE == rive


def test_the_brains_load_without_the_manifest(monkeypatch):
    _fresh(monkeypatch)
    monkeypatch.setattr(engine.httpx, "get", _refused)
    monkeypatch.setattr(engine, "MANIFEST_ATTEMPTS", 1)
    results = engine.reload_all()
    assert results.get("talkprep") is True
    assert not engine.plugins_synced()
