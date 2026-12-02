"""Observe LocalFunction's result and actual callback count for two public schemas."""

import argparse
import asyncio
import hashlib
import json
import logging
import os
import platform
import subprocess
import sys
from contextlib import redirect_stdout
from importlib.metadata import version
from pathlib import Path


def git(checkout, *args):
    return subprocess.check_output(["git", "-C", checkout, *args], text=True).strip()


async def probe(checkout):
    sys.path.insert(0, str(checkout))
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    logging.disable(logging.CRITICAL)

    from openjiuwen.core.common.exception.errors import ValidationError
    from openjiuwen.core.common.utils import schema_utils
    from openjiuwen.core.foundation.tool import LocalFunction, ToolCard

    assert Path(schema_utils.__file__).resolve().is_relative_to(checkout)
    if git(checkout, "status", "--porcelain", "--", "openjiuwen"):
        raise RuntimeError("Commit tracked package changes before capturing evidence")

    groups = (
        ("color", "string", ["red", "green"], [
            ({"color": "red"}, "str", "red"),
            ({"color": "green"}, "str", "green"),
            ({"color": "blue"}, None, None),
            ({}, None, None),
        ]),
        ("level", "integer", [1, 2], [
            ({"level": "1"}, "int", 1),
            ({"level": "3"}, None, None),
        ]),
    )
    result = []
    for name, kind, permitted, cases in groups:
        calls = []
        def record(**kw):
            calls.append(kw[name])
            return kw[name]

        schema = {
            "type": "object",
            "properties": {name: {"type": kind, "enum": permitted}},
            "required": [name],
            "additionalProperties": False,
        }
        card = ToolCard(name=f"record_{name}", description="Record one value", input_params=schema)
        tool = LocalFunction(card, record)
        rows = []
        for payload, expected_type, expected_value in cases:
            calls.clear()
            try:
                value = await tool.invoke(payload)
            except ValidationError:
                observed = "ValidationError"
                matched = expected_type is None and not calls
            else:
                actual_type = type(value).__name__
                observed = f"{json.dumps(value)} ({actual_type})"
                matched = (actual_type == expected_type and value == expected_value
                           and len(calls) == 1 and type(calls[0]) is type(value) and calls[0] == value)
            rows.append((json.dumps(payload), observed, len(calls), matched))
        result.append((name, kind, permitted, rows))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkout", type=Path, required=True)
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    with redirect_stdout(sys.stderr):
        results = asyncio.run(probe(checkout))
    print("HEAD     " + git(checkout, "rev-parse", "HEAD") + "   (git rev-parse HEAD)")
    print(f"RUNTIME  Python {platform.python_version()}  /  Pydantic {version('pydantic')}"
          f"  /  jsonschema {version('jsonschema')}")
    print("PROBE    " + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16] + "   (SHA-256 prefix)")
    failures = total = 0
    for name, kind, permitted, rows in results:
        print(f"\n{name.upper()}  /  {kind}  /  enum {json.dumps(permitted)}  /  required")
        print(f"{'Input':<23}{'Returned value (type) or error':<33}{'Callback calls':<18}Check")
        for payload, observed, n_calls, matched in rows:
            status = "PASS" if matched else "FAIL"
            print(f"{payload:<23}{observed:<33}{n_calls:<18}{status}")
            total += 1
            failures += not matched
    print(f"\n{total - failures}/{total} passed    {failures} failed")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
