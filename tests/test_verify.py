"""比对两个独立仿真回合。"""

import pytest


def test_verify_dispatch(monkeypatch, capsys):
    from src.vla_manipulation import api
    from src.vla_manipulation.launchers.cli import main

    for args in [[], ["first"]]:
        monkeypatch.setattr("sys.argv", ["main.py", "baseline", "verify", *args])
        with pytest.raises(SystemExit):
            main()
    monkeypatch.setattr(api, "verify", lambda a, b: {"case": a + b})
    monkeypatch.setattr(
        "sys.argv", ["main.py", "baseline", "verify", "first", "second"]
    )
    main()
    assert "firstsecond" in capsys.readouterr().out
