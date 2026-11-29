"""One retry loop for the two download destinations (#159).

``fetch_dbc_bytes`` keeps a file in memory under a payload limit; ``download_base`` writes
the CNES base to disk through a ``.part`` file. Both go through
``fetch.with_retries`` and ``fetch.retrieve``, so a fix to the retry or to the transient
550 reaches both. The FTP connection is `fake_ftp`, answering as the server did
(evidence/2026-10-14-ftp-550-conexao-de-dados.md); the bytes are the real CNES fixture
ZIP (tests/fixtures/FIXTURES.md).
"""

from __future__ import annotations

import ast
import ftplib
from collections.abc import Callable
from pathlib import Path

import pytest

from omnisus._loop import run_sync
from omnisus.sources.cnes.importers import master_ftp
from omnisus.sources.cnes.importers.master_ftp import download_base
from omnisus.sources.datasus_ftp.fetch import fetch_dbc_bytes
from tests.support import fake_ftp
from tests.support.listings import fixture_entry

FIXTURE = (
    Path(__file__).resolve().parents[3]
    / "fixtures"
    / "cnes_base"
    / "BASE_DE_DADOS_CNES_202312.ZIP"
)
RAW = FIXTURE.read_bytes()


def _to_memory(_tmp_path: Path) -> bytes:
    entry = fixture_entry("/cnes", FIXTURE.name, RAW)
    return run_sync(lambda: fetch_dbc_bytes(entry, backoff_seconds=0))


def _to_disk(tmp_path: Path) -> bytes:
    return download_base("202312", tmp_path, backoff_seconds=0).path.read_bytes()


DESTINATIONS = pytest.mark.parametrize("download", [_to_memory, _to_disk], ids=["memory", "disk"])


def _serve(monkeypatch: pytest.MonkeyPatch, **replies: list[object]) -> list[str]:
    replies.setdefault("CWD", [fake_ftp.CWD_OK])
    replies.setdefault("MDTM", ["213 20240112212745"])
    replies.setdefault("RETR", [RAW])
    replies.setdefault("SIZE", [len(RAW)])
    return fake_ftp.serve(monkeypatch, **replies)


@DESTINATIONS
def test_a_transient_550_is_retried_on_both_destinations(
    download: Callable[[Path], bytes], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    sent = _serve(monkeypatch, RETR=[fake_ftp.ABORTED, RAW])
    assert download(tmp_path) == RAW
    assert sent.count("RETR") == 2


@DESTINATIONS
def test_both_destinations_go_to_the_overridden_host(
    download: Callable[[Path], bytes], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _serve(monkeypatch)
    hosts: list[str] = []
    monkeypatch.setattr(ftplib.FTP, "connect", lambda _self, host, *_: hosts.append(host))
    monkeypatch.setenv("OMNISUS_FTP_HOST", "mirror.example.org")
    assert download(tmp_path) == RAW
    assert hosts == ["mirror.example.org"]


def test_the_cnes_base_download_uses_no_private_name_of_the_ftp_modules() -> None:
    tree = ast.parse(Path(master_ftp.__file__).read_text(encoding="utf-8"))
    private = [
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and (node.module or "").startswith("omnisus.sources.datasus_ftp")
        for alias in node.names
        if alias.name.startswith("_")
    ]
    assert private == []
