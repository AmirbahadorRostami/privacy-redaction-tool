"""Check the supported launch path and the interactive data boundary."""
import logging
import os
from pathlib import Path
import sys
from subprocess import CompletedProcess

import pytest

from redact import cli, pipeline

SENTINEL = Path("data/smoke/privacy-sentinel.txt")


def test_ui_launcher_enforces_local_settings(monkeypatch):
    monkeypatch.setenv("STREAMLIT_SERVER_ADDRESS", "0.0.0.0")
    monkeypatch.setenv("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "true")
    monkeypatch.setenv("HF_HUB_OFFLINE", "0")

    def run(command, *, env, check):
        assert command[:4] == [sys.executable, "-m", "streamlit", "run"]
        assert Path(command[4]).is_file()
        assert {
            "--server.address=127.0.0.1",
            "--browser.serverAddress=127.0.0.1",
            "--browser.gatherUsageStats=false",
            "--server.enableStaticServing=false",
            "--server.enableCORS=true",
            "--server.enableXsrfProtection=true",
            "--client.showErrorDetails=none",
            "--client.showErrorLinks=false",
        } <= set(command[5:])
        assert all(env[name] == "1" for name in (
            "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY",
        ))
        assert check is False
        return CompletedProcess(command, 7)

    monkeypatch.setattr("subprocess.run", run)
    try:
        result = cli.main(["ui"])
    except SystemExit as error:
        result = error.code
    assert result == 7
    assert os.environ["HF_HUB_OFFLINE"] == "0"


@pytest.fixture
def app():
    testing = pytest.importorskip("streamlit.testing.v1")
    from redact import __file__ as package_file

    script = Path(package_file).with_name("streamlit_app.py")
    if script.is_file():
        return testing.AppTest.from_file(str(script)).run()
    # A checkout before A11 has no interactive page.
    return testing.AppTest.from_string("").run()


def test_browser_privacy_script_is_static_and_targets_the_prompt(app):
    html = app.get("html")
    assert len(html) == 1
    assert html[0].proto.unsafe_allow_javascript
    script = html[0].proto.body
    assert ".st-key-prompt textarea" in script
    assert "spellcheck" in script and "false" in script

    app.text_area[0].set_value(SENTINEL.read_text(encoding="utf-8")).run()
    app.button[0].click().run()
    assert app.get("html")[0].proto.body == script


def _local_workspace(tmp_path, monkeypatch):
    policy = Path("config/privacy-policy-v1.0.json")
    destination = tmp_path / policy
    destination.parent.mkdir()
    destination.write_bytes(policy.read_bytes())
    monkeypatch.chdir(tmp_path)


def test_rules_preview_keeps_text_in_session_and_invalidates_it_on_edit(app, tmp_path, monkeypatch, capsys):
    from redact.scanner import MAX_INPUT_CHARS

    text = SENTINEL.read_text(encoding="utf-8").strip()
    assert not app.exception
    assert app.text_area[0].proto.max_chars == MAX_INPUT_CHARS
    _local_workspace(tmp_path, monkeypatch)
    capsys.readouterr()
    app.text_area[0].set_value(text).run()
    app.button[0].click().run()
    assert not app.exception
    assert app.text_area[0].value == text
    assert any("PRIVACY_A11_FICTIONAL" in element.value and
               "ava.private@example.invalid" not in element.value for element in app.text)
    assert all("PRIVACY_A11_FICTIONAL" not in output for output in capsys.readouterr())
    assert set(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == {
        Path("config"), Path("config/privacy-policy-v1.0.json"),
    }

    app.text_area[0].set_value("Edited fictional input").run()
    assert all("PRIVACY_A11_FICTIONAL" not in element.value for element in app.text)


def test_model_error_clears_preview_and_suppresses_input_bearing_diagnostics(
    app, monkeypatch, caplog, capsys
):
    text = SENTINEL.read_text(encoding="utf-8").strip()
    app.text_area[0].set_value(text).run()
    app.button[0].click().run()
    assert app.text

    def fail(text, *args, **kwargs):
        print(text)
        print(text, file=sys.stderr)
        logging.getLogger("test.runtime").error("%s", text)
        raise RuntimeError(text)

    monkeypatch.setattr(pipeline, "analyze", fail)
    app.selectbox[0].select("Qwen3-4B").run()
    assert not app.text
    capsys.readouterr()
    app.button[0].click().run()
    assert not app.exception
    assert app.error[0].value == "Analysis failed. Check the selected local detector setup and try again."
    assert app.text_area[0].value == text
    assert not app.text
    assert "PRIVACY_A11_FICTIONAL" not in caplog.text
    assert all("PRIVACY_A11_FICTIONAL" not in output for output in capsys.readouterr())


def test_missing_model_is_an_explicit_error_without_a_rules_fallback(app, tmp_path, monkeypatch):
    _local_workspace(tmp_path, monkeypatch)
    app.selectbox[0].select("Base Laya")
    app.text_area[0].set_value("Please email ava.private@example.invalid.").run()
    app.button[0].click().run()
    assert not app.exception
    assert "Local model unavailable" in app.error[0].value
    assert not app.text


def test_fictional_sentinel_is_reviewable_and_safe_to_use():
    text = SENTINEL.read_text(encoding="utf-8")
    assert "PRIVACY_A11_FICTIONAL" in text
    assert "@example.invalid" in text
