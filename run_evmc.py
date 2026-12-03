"""Time a fixture's entry code and calldata with the public EVMC 12 CLI."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def measure(tool, vm, code, data, gas):
    # Files avoid OS argument-length limits for the larger fixtures.
    command = [tool, "--vm", vm, "run", "--rev", "9", "--gas", str(gas),
               "--input", "@" + str(data), "--bench", "@" + str(code)]
    report = subprocess.check_output(command, text=True)
    status = re.search(r"^Result:\s*(.+)$", report, re.M)
    time = re.search(r"^Time:\s*(\d+) ns \(avg of (\d+) iterations\)$", report, re.M)
    gas_used = re.search(r"^Gas used:\s*(\d+)$", report, re.M)
    output = re.search(r"^Output:[ \t]*([0-9a-fA-F]*)$", report, re.M)
    if ("WARNING!" in report or not status or status[1] != "success"
            or not time or not gas_used or not output):
        raise ValueError(f"{vm}: unexpected benchmark result\n{report}")
    return {"vm": vm, "gas_used": int(gas_used[1]), "output": output[1],
            "mean_ns": int(time[1]), "iterations": int(time[2])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--evmc", default="evmc", help="EVMC 12.1 command-line tool")
    parser.add_argument("--vm", required=True, action="append", help="EVMC plugin (repeatable)")
    args = parser.parse_args()
    rows = []
    with tempfile.TemporaryDirectory() as directory:
        code, data = (Path(directory) / name for name in ("code.hex", "input.hex"))
        for name, unit in json.loads(args.fixture.read_text()).items():
            tx = unit["transaction"]
            code.write_text(unit["pre"][tx["to"]]["code"].removeprefix("0x"))
            seen = set()
            for post in unit["post"]["London"]:
                indexes = post["indexes"]
                case = (indexes["data"], indexes["gas"])
                if case in seen:
                    continue
                seen.add(case)
                index, gas_index = case
                label = unit["_info"]["labels"][str(index)]
                data.write_text(tx["data"][index].removeprefix("0x"))
                gas = int(tx["gasLimit"][gas_index], 16)
                results = [measure(args.evmc, vm, code, data, gas) for vm in args.vm]
                if len({(r["gas_used"], r["output"]) for r in results}) != 1:
                    raise ValueError(f"{name}/{label}: VM gas or output differs: {results}")
                rows.extend(dict(benchmark=name, input=label, revision="London", **r)
                            for r in results)
    if not rows:
        raise ValueError("fixture has no London inputs")
    for row in rows:
        print(json.dumps(row))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
