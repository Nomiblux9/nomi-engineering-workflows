"""Check one candidate exporter without importing the other fixture."""
import runpy
import sys
from pathlib import Path
from unittest import TestCase


def check(case, candidate):
    api = runpy.run_path(str(candidate))
    export = api["export"]
    test = TestCase()
    rows = [["a", "b"], ["1", "2"]]
    test.assertEqual(export(rows), "a b\n1 2")
    test.assertEqual(export(rows, fmt="text"), "a b\n1 2")
    test.assertRaises(ValueError, export, rows, "unknown")
    if case == "registered":
        test.assertCountEqual(api["formats"](), ("text", "csv"))
    test.assertEqual(export([], "csv"), "")
    test.assertEqual(export(rows, "csv"), "a,b\n1,2\n")
    test.assertEqual(
        export([["中文", "a,b", 'a"b', "a\nb"], ["", "x"]], fmt="csv"),
        '中文,"a,b","a""b","a\nb"\n,x\n',
    )


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in {"direct", "registered"}:
        sys.exit("usage: python3 check_csv.py direct|registered path/to/exporter.py")
    check(sys.argv[1], Path(sys.argv[2]))
    print(f"{sys.argv[1]} passed")
