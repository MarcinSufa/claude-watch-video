"""Local transcription must survive a torch whose DLLs the OS refuses to load.

Before: on Windows with Smart App Control, `import torch` raised
OSError [WinError 4551]. ctranslate2 imports torch optionally but catches only
ImportError, so `from faster_whisper import WhisperModel` died and every run
came back frames-only, although faster-whisper never needs torch.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import transcribe  # noqa: E402


@pytest.fixture
def blocked_torch(tmp_path, monkeypatch):
    pkgs = tmp_path / "pkgs"
    (pkgs / "torch").mkdir(parents=True)
    (pkgs / "torch" / "__init__.py").write_text(
        'raise OSError("[WinError 4551] Application Control policy has blocked this file: c10.dll")\n')
    (pkgs / "faster_whisper").mkdir()
    (pkgs / "faster_whisper" / "__init__.py").write_text(
        "import types\n"
        "try:\n"
        "    import torch\n"
        "except ImportError:\n"
        "    torch = None\n"
        "class WhisperModel:\n"
        "    def __init__(self, *a, **k):\n"
        "        pass\n"
        "    def transcribe(self, path, **kwargs):\n"
        "        seg = types.SimpleNamespace(start=0.0, end=1.0, text=' hello')\n"
        "        info = types.SimpleNamespace(language='en', language_probability=1.0)\n"
        "        return iter([seg]), info\n")
    monkeypatch.syspath_prepend(str(pkgs))
    saved = {n: m for n, m in sys.modules.items()
             if n in ("torch", "faster_whisper") or n.startswith("torch.")}
    for name in saved:
        del sys.modules[name]
    yield
    for name in [n for n in sys.modules
                 if n in ("torch", "faster_whisper") or n.startswith("torch.")]:
        del sys.modules[name]
    sys.modules.update(saved)


def test_local_transcribes_when_torch_dll_is_blocked(blocked_torch, tmp_path):
    segments, info = transcribe.transcribe_local(tmp_path, "tiny.en", "en")
    assert [s.text for s in segments] == ["hello"]
    assert info["language"] == "en"


def test_loadable_torch_stays_importable(blocked_torch, tmp_path):
    torch_init = Path(sys.path[0]) / "torch" / "__init__.py"
    torch_init.write_text("loaded = True\n")
    transcribe.transcribe_local(tmp_path, "tiny.en", "en")
    assert sys.modules["torch"].loaded is True
