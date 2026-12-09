import io
import sys

import pytest
from dotenv import dotenv_values

from reed_bench import __main__ as cli
from reed_bench import livekit_config


@pytest.fixture(autouse=True)
def remove_livekit_environment(monkeypatch):
    for field in livekit_config.FIELDS:
        monkeypatch.delenv(field, raising=False)


def test_first_launch_remembers_skipping(tmp_path, monkeypatch):
    answers = iter([""])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    livekit_config.configure_livekit(first_run=True, root=tmp_path)
    livekit_config.configure_livekit(first_run=True, root=tmp_path)
    assert not (tmp_path / ".env").exists()


def test_setup_and_rotation_preserve_other_configuration(tmp_path, monkeypatch, capsys):
    path = tmp_path / ".env"
    path.write_text("# Other integration\nOTHER_PROVIDER_KEY=keep\n", encoding="utf-8")
    answers = iter(["yes", "wss://first.livekit.cloud", "wss://second.livekit.cloud"])
    credentials = iter(["first-key", "first-secret", "second-key", "second-secret"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(livekit_config, "getpass", lambda prompt: next(credentials))
    monkeypatch.setattr(livekit_config, "find_spec", lambda name: object())

    livekit_config.configure_livekit(first_run=True, root=tmp_path)
    assert dotenv_values(path)["LIVEKIT_API_SECRET"] == "first-secret"
    livekit_config.configure_livekit(first_run=True, root=tmp_path)
    livekit_config.configure_livekit(root=tmp_path)

    assert dotenv_values(path) == {
        "OTHER_PROVIDER_KEY": "keep",
        "LIVEKIT_URL": "wss://second.livekit.cloud",
        "LIVEKIT_API_KEY": "second-key",
        "LIVEKIT_API_SECRET": "second-secret",
    }
    assert "# Other integration" in path.read_text("utf-8")
    assert "second-secret" not in capsys.readouterr().out


def test_existing_cloud_credentials_skip_setup(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text(
        "LIVEKIT_URL=wss://existing.livekit.cloud\nLIVEKIT_API_KEY=key\nLIVEKIT_API_SECRET=secret\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("builtins.input", lambda prompt: pytest.fail("Setup requested again"))
    livekit_config.configure_livekit(first_run=True, root=tmp_path)


def test_incomplete_credentials_leave_dotenv_intact(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    original = "LIVEKIT_URL=wss://existing.livekit.cloud\nOTHER_PROVIDER_KEY=keep\n"
    path.write_text(original, encoding="utf-8")
    monkeypatch.setattr("builtins.input", lambda prompt: "wss://different.livekit.cloud")
    credentials = iter(["replacement-key", ""])
    monkeypatch.setattr(livekit_config, "getpass", lambda prompt: next(credentials))

    with pytest.raises(ValueError, match="Enter both a LiveKit API key and API secret"):
        livekit_config.configure_livekit(root=tmp_path)

    assert path.read_text("utf-8") == original


@pytest.mark.parametrize(
    ("arguments", "terminal", "expected"),
    [
        (["--setup-livekit"], True, ["local", "first setup", "serve"]),
        (["--setup-livekit"], False, ["local", "serve"]),
        (["--setup-livekit", "--no-browser"], True, ["local", "serve"]),
        (["--setup-livekit", "--run", "smoke"], True, ["local", "headless"]),
        (["--configure-livekit"], True, ["configure"]),
    ],
)
def test_cli_only_prompts_for_interactive_setup(monkeypatch, arguments, terminal, expected):
    order = []
    monkeypatch.setattr(sys, "argv", ["reed-qr-bench", *arguments])
    for stream in ("stdin", "stderr"):
        monkeypatch.setattr(sys, stream, io.StringIO())
        monkeypatch.setattr(getattr(sys, stream), "isatty", lambda: terminal)

    def install():
        order.append("local")
        return "livekit-server"

    def run(async_operation):
        order.append("headless")
        async_operation.close()

    monkeypatch.setattr(cli, "install_livekit", install)
    monkeypatch.setattr(
        cli,
        "configure_livekit",
        lambda first_run: order.append("first setup" if first_run else "configure"),
    )
    monkeypatch.setattr(cli, "create_app", lambda **kwargs: None)
    monkeypatch.setattr(cli.web, "run_app", lambda *args, **kwargs: order.append("serve"))
    monkeypatch.setattr(cli.asyncio, "run", run)

    cli.launch()

    assert order == expected
