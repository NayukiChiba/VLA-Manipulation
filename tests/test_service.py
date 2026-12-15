"""单客户端流协议的输入拒绝和回合隔离。"""

import json
from base64 import b64encode
from io import StringIO

import pytest

from src.vla_manipulation.application.use_cases.policy.service import stream

IMAGE = b64encode(bytes(range(256)) * 768).decode()
PREDICT = {"op": "predict", "external": IMAGE, "wrist": IMAGE, "state": [0] * 8}
RESET = {"op": "reset", "instruction": "open the drawer"}


def call(*requests, language=True):
    source = StringIO("".join(json.dumps(r) + "\n" for r in requests))
    sink = StringIO()

    def begin(text):
        assert text == (RESET["instruction"] if language else None)
        return lambda a, b, s: [[2, -2, *s[:5]]] * 3

    stream(source, sink, begin, language)
    return [json.loads(line) for line in sink.getvalue().splitlines()]


def test_calls():
    err, reset, chunk = call(PREDICT, RESET, PREDICT)
    assert err["reset_required"] and reset["ready"]
    assert chunk["actions"] == [[1, -1, 0, 0, 0, 0, 0]] * 3
    assert call(RESET, language=False)[0]["reset_required"]
    assert call({"op": "reset"}, PREDICT, language=False)[1] == chunk


@pytest.mark.parametrize(
    "bad",
    [
        {"state": [float("nan")] * 8},
        {"state": [True] * 8},
        {"state": [1] * 9},
        {"task_id": 0},
        {"wrist": IMAGE[:-1] + "!"},
        {"external": "x" * 600000},
    ],
)
def test_bad_packet(bad):
    rows = call(RESET, {**PREDICT, **bad}, PREDICT, RESET)
    assert len(rows) == 4 and rows[-1]["ready"]
    assert rows[1]["reset_required"] and rows[2]["reset_required"]


def test_service_dispatch(monkeypatch, capsys):
    from src.vla_manipulation import api
    from src.vla_manipulation.launchers.cli import main

    def handler(folder, group, source, sink):
        assert str(folder) == "demo" and group == "combined"
        print("loading")
        print("{}", file=sink)

    monkeypatch.setattr(api, "serve", handler)
    monkeypatch.setattr("sys.argv", ["main.py", "serve", "demo"])
    main()
    captured = capsys.readouterr()
    assert captured.out == "{}\n" and captured.err == "loading\n"


@pytest.mark.parametrize("name", ["act", "combined", "smolvla"])
def test_smoke_dispatch(name, monkeypatch, capsys):
    from src.vla_manipulation import api
    from src.vla_manipulation.launchers.cli import main

    monkeypatch.setattr(api, "smoke", lambda folder, group: [str(folder), group])
    monkeypatch.setattr(
        "sys.argv", ["main.py", "verify-model", "model", "--group", name]
    )
    main()
    assert json.loads(capsys.readouterr().out) == ["model", name]
