import io
import json

from aspirant import updater


def test_versions_compare_as_numbers():
    assert updater.version_tuple("v0.1.10") > updater.version_tuple("0.1.9")
    assert updater.version_tuple("v0.2.0") > updater.version_tuple("0.1.99")
    assert updater.version_tuple("v0.1.0") == updater.version_tuple("0.1.0")


def _fake_release(tag, name="AspirantsRecord.exe"):
    body = json.dumps({"tag_name": tag, "html_url": "https://example/rel",
                       "assets": [{"name": name, "size": 3, "browser_download_url": "https://example/x"}]})
    return lambda req, timeout=0: io.BytesIO(body.encode())


def test_update_shows_only_for_a_newer_release(monkeypatch):
    monkeypatch.setattr(updater, "__version__", "0.1.0")
    monkeypatch.setattr(updater, "latest_tag", lambda: "v0.1.1")
    u = updater.Updater(on_quit=lambda: None)
    monkeypatch.setattr(updater.urllib.request, "urlopen", _fake_release("v0.1.0"))
    u.check()
    assert u.status == "idle"
    monkeypatch.setattr(updater.urllib.request, "urlopen", _fake_release("v0.1.1", name="other.zip"))
    u.check()
    assert u.status == "idle"           # a release without the .exe is ignored
    monkeypatch.setattr(updater.urllib.request, "urlopen", _fake_release("v0.1.1"))
    u.check()
    assert (u.status, u.latest) == ("available", "0.1.1")


def test_no_api_call_when_the_tag_is_not_newer(monkeypatch):
    monkeypatch.setattr(updater, "__version__", "0.1.3")
    monkeypatch.setattr(updater, "latest_tag", lambda: "v0.1.3")
    def boom(*a, **k):
        raise AssertionError("API should not be called")
    monkeypatch.setattr(updater.urllib.request, "urlopen", boom)
    u = updater.Updater(on_quit=lambda: None)
    u.check()
    assert u.status == "idle"
