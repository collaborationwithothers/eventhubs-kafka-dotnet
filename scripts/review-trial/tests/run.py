#!/usr/bin/env python3
"""Run every test, a few at a time. Each has its own temporary folder, so they do not disturb each other."""
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True


def names(suite):
    for item in suite:
        yield from names(item) if isinstance(item, unittest.TestSuite) else [item.id()]


def one(name):
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", name], cwd=HERE, capture_output=True, text=True)
    return name, done.returncode, done.stderr


found = sorted(names(unittest.defaultTestLoader.loadTestsFromName("test_trial")))
with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as pool:
    results = list(pool.map(one, found))
failed = [(name, errors) for name, code, errors in results if code]
for name, errors in failed:
    print(errors)
skipped = sum("skipped=" in errors for _, code, errors in results if not code)
print("%d tests, %d failed, %d skipped" % (len(results), len(failed), skipped))
sys.exit(bool(failed) or not results)
