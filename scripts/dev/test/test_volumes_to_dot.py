import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).parents[2] / "user" / "volumes-to-dot.py"


@pytest.mark.parametrize("from_stdin", [False, True])
@pytest.mark.parametrize("to_file", [False, True])
@pytest.mark.parametrize("labels", ["ascii", "unicode", "escaped"])
def test_cli_encodings(tmp_path, from_stdin, to_file, labels):
    volume, placement = ("world", "placement")
    if labels != "ascii":
        volume, placement = ("\U0001f600", "\u03b8\u00e9")
    data = {
        "volumes": [volume, ""],
        "volume_instances": [placement],
        "world": 0,
        "children": [[0], []],
        "instance_to_volume": [1],
    }
    payload = json.dumps(data, ensure_ascii=labels == "escaped").encode("utf-8")
    use_ids = labels != "ascii"
    expected = os.linesep.join(
        [
            "digraph volumes {",
            "  rankdir=TB",
            '  node [fontname="Helvetica", shape=box, style="rounded,filled",'
            " fillcolor=lightblue]",
            "",
            f'  v0 [label="{volume}\\nV{{0}}"]' if use_ids else '  v0 [label="world"]',
            '  v1 [label="V{1}"]' if use_ids else '  v1 [label="v1"]',
            "",
            f'  v0 -> v1 [label="{placement}\\nVI{{0}}"]'
            if use_ids
            else '  v0 -> v1 [label="placement"]',
            "}",
            "",
        ]
    ).encode("utf-8")
    assert run_cli(tmp_path, payload, from_stdin, to_file, use_ids) == expected


def test_cli_stdin_bom(tmp_path):
    payload = (
        b'\xef\xbb\xbf{"volumes": ["world"], "volume_instances": [], "world": 0,'
        b' "children": [[]], "instance_to_volume": []}'
    )
    dot = run_cli(tmp_path, payload, from_stdin=True, to_file=False, use_ids=False)
    assert dot.startswith(b"digraph volumes {")
    assert b'v0 [label="world"]' in dot


def run_cli(tmp_path, payload, from_stdin, to_file, use_ids):
    source = tmp_path / "volumes.json"
    target = tmp_path / "volumes.dot"
    cmd = [sys.executable, "-B", "-X", "utf8=0", str(_SCRIPT)]
    if from_stdin:
        cmd.append("-")
    else:
        source.write_bytes(payload)
        cmd.append(str(source))
    if to_file:
        cmd.extend(["-o", str(target)])
    if use_ids:
        cmd.append("--ids")
    env = dict(
        os.environ, LC_ALL="C", PYTHONCOERCECLOCALE="0", PYTHONIOENCODING="cp1253"
    )
    result = subprocess.run(
        cmd,
        input=payload if from_stdin else b"",
        capture_output=True,
        env=env,
        cwd=tmp_path,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    if to_file:
        assert result.stdout == b""
        return target.read_bytes()
    return result.stdout
