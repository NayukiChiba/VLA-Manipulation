"""公开附件不允许夹带论文、越界路径或覆盖已有结果。"""

import pytest

from src.vla_manipulation.infrastructure.storage.release import (
    REQUIRED,
    install,
    package,
)


def test_round_trip(tmp_path):
    fixture = tmp_path / "input"
    fixture.write_bytes(b"sample")
    files = dict.fromkeys(
        REQUIRED | {"model/act_02000_abcdef123456.safetensors"}, fixture
    )
    for extra in ("../report.pdf", "reports/final.pdf", ".env"):
        with pytest.raises(ValueError, match="未登记"):
            package({**files, extra: fixture}, tmp_path)
    archive = package(files, tmp_path)
    target = tmp_path / "installed"
    assert len(install(archive, target)) == len(files)
    install(archive, target)
    local = target / "evaluation.md"
    local.write_bytes(b"mine")
    with pytest.raises(ValueError, match="冲突"):
        install(archive, target)
    assert local.read_bytes() == b"mine"
    archive.write_bytes(b"bad")
    with pytest.raises(ValueError, match="SHA-256"):
        install(archive, target)


def test_verify_dispatch(monkeypatch, capsys):
    from src.vla_manipulation import api
    from src.vla_manipulation.launchers.cli import main

    monkeypatch.setattr(api, "review", lambda: {"files": 7})
    monkeypatch.setattr("sys.argv", ["main.py", "verify"])
    main()
    assert "files" in capsys.readouterr().out
    monkeypatch.setattr("sys.argv", ["main.py", "verify", "first"])
    with pytest.raises(SystemExit):
        main()
    monkeypatch.setattr(api, "verify", lambda a, b: {"case": a + b})
    monkeypatch.setattr("sys.argv", ["main.py", "verify", "first", "second"])
    main()
    assert "firstsecond" in capsys.readouterr().out
