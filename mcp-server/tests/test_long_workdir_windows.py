"""A workdir too deep for Windows MAX_PATH must stop the run up front, with a
message naming the cause, instead of a bare WinError 206 at workdir.mkdir.

Reported in issue #17: a --workdir of about 230 characters failed with
`FileNotFoundError: [WinError 206]` before any work; `C:/tmp/watch-<slug>`
ran fine. Falling back to the short default is not an option: the MCP job_id
is the workdir path, so a silent switch would leave the caller polling a
directory nothing writes to.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "mcp-server"))
import _common  # noqa: E402
import server  # noqa: E402
import watch_video  # noqa: E402


def _deep_workdir(tmp_path: Path) -> Path:
    deep = tmp_path / ("d" * 120) / ("e" * 120)
    assert len(str(deep)) > _common.WINDOWS_MAX_WORKDIR
    return deep


def test_cli_rejects_deep_workdir_on_windows(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "platform", "win32")
    deep = _deep_workdir(tmp_path)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"x")
    monkeypatch.setattr(sys, "argv", ["watch_video.py", str(video),
                                      "--workdir", str(deep)])

    with pytest.raises(SystemExit) as exc:
        watch_video._entry()

    assert exc.value.code == _common.ExitCode.BAD_INPUT
    assert "--workdir" in exc.value.watch_msg
    assert str(_common.WINDOWS_MAX_WORKDIR) in exc.value.watch_msg
    assert not deep.exists()


def test_workdir_at_the_limit_passes(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    path = "c:/" + "a" * (_common.WINDOWS_MAX_WORKDIR - 3)
    assert _common.workdir_length_error(Path(path)) is None
    assert _common.workdir_length_error(Path(path + "b")) is not None


def test_server_mirrors_the_cli_limit():
    assert server.WINDOWS_MAX_WORKDIR == _common.WINDOWS_MAX_WORKDIR


def test_posix_has_no_limit(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert _common.workdir_length_error(Path("/" + "a" * 400)) is None


def test_downloaded_name_fits_under_the_limit():
    import fetch
    name = fetch.sanitize_filename("r" * 300 + ".mp4", fallback="attachment-1")
    assert name.endswith(".mp4")
    staging = _common.atomic_path(Path("c:/" + "w" * (_common.WINDOWS_MAX_WORKDIR - 3)) / name)
    assert len(str(staging)) < 260


def test_batch_marks_a_deep_item_failed_without_creating_it(monkeypatch, tmp_path):
    import watch_batch
    monkeypatch.setattr(sys, "platform", "win32")
    batch_dir = _deep_workdir(tmp_path)
    monkeypatch.setattr(watch_batch.subprocess, "run",
                        lambda *a, **k: pytest.fail("pipeline must not start"))

    item = watch_batch.run_one("PROJ-1", batch_dir, [], 1, 1)

    assert item["status"] == "failed"
    assert item["exit_code"] == _common.ExitCode.BAD_INPUT
    assert "--workdir" in item["error"]
    assert not batch_dir.exists()


def test_batch_rejects_a_deep_batch_dir_before_creating_it(monkeypatch, tmp_path):
    import watch_batch
    monkeypatch.setattr(sys, "platform", "win32")
    batch_dir = _deep_workdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["watch_batch.py", "--inputs", "PROJ-1",
                                      "--batch-dir", str(batch_dir)])

    with pytest.raises(SystemExit) as exc:
        watch_batch.main()

    assert exc.value.code == _common.ExitCode.BAD_INPUT
    assert exc.value.watch_msg.startswith("--batch-dir")
    assert not batch_dir.exists()


def test_batch_measures_a_relative_batch_dir_resolved(monkeypatch, tmp_path):
    import watch_batch
    cwd = tmp_path / ("c" * 110)
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "argv", ["watch_batch.py", "--inputs", "PROJ-1",
                                      "--batch-dir", "out"])

    with pytest.raises(SystemExit) as exc:
        watch_batch.main()

    assert exc.value.code == _common.ExitCode.BAD_INPUT
    assert not (cwd / "out").exists()


@pytest.mark.parametrize("tool", [server.watch_video, server.watch_video_start])
def test_mcp_tools_reject_deep_workdir_before_writing(monkeypatch, tmp_path, tool):
    monkeypatch.setattr(sys, "platform", "win32")
    deep = _deep_workdir(tmp_path)

    with pytest.raises(ValueError, match="workdir"):
        asyncio.run(tool(input_ref="clip.mp4", workdir=str(deep)))

    assert not deep.exists()
