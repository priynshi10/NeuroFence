"""Unit tests for safe offline GGUF binary header inspection."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest

from backend.app.core.gguf_inspector import inspect_gguf_header


def test_inspect_valid_gguf_header(tmp_path: Path) -> None:
    gguf_file = tmp_path / "tiny-quant.gguf"
    payload = b"GGUF" + struct.pack("<IQQ", 3, 128, 24) + (b"\x00" * 64)
    gguf_file.write_bytes(payload)

    info = inspect_gguf_header(gguf_file)
    assert info.is_valid_header is True
    assert info.magic == "GGUF"
    assert info.version == 3
    assert info.tensor_count == 128
    assert info.metadata_kv_count == 24
    assert len(info.sha256) == 64


def test_rejects_invalid_gguf_magic_and_truncated_files(tmp_path: Path) -> None:
    bad_magic = tmp_path / "not_gguf.gguf"
    bad_magic.write_bytes(b"PKLE" + struct.pack("<IQQ", 3, 10, 2))
    with pytest.raises(ValueError, match="magic"):
        inspect_gguf_header(bad_magic)

    truncated = tmp_path / "short.gguf"
    truncated.write_bytes(b"GGUF\x03")
    with pytest.raises(ValueError, match="truncated"):
        inspect_gguf_header(truncated)
