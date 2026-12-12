"""Reproduce the Actor–Evaluator–Reflection loop on trusted arithmetic fixtures."""

import ast
import hashlib
import inspect
import re
import textwrap
import unittest
from collections import deque
from dataclasses import dataclass

from sandbox_guardian import MemoryRecord, SandboxGuardian


FRAME = re.compile(r'^\s*File ".+?", line (\d+), in (\S+)', re.MULTILINE)


@dataclass(frozen=True)
class Diagnostic:
    kind: str
    message: str
    function: str
    line: int | None


def parse_traceback(report):
    frames = FRAME.findall(report)
    line, function = frames[-1] if frames else (None, "")
    final_line = report.strip().splitlines()[-1]
    kind, _, message = final_line.partition(":")
    return Diagnostic(kind, message.strip(), function, int(line) if line else None)


def evaluate(candidate):
    """Run real unit tests for a predeclared, trusted fixture function."""
    checks = [
        unittest.FunctionTestCase(lambda: unittest.TestCase().assertEqual(candidate([2, 4]), 3)),
        unittest.FunctionTestCase(lambda: unittest.TestCase().assertEqual(candidate([]), 0)),
    ]
    result = unittest.TestResult()
    unittest.TestSuite(checks).run(result)
    return [parse_traceback(trace) for _, trace in (*result.errors, *result.failures)]


def reflect(diagnostic):
    if diagnostic.kind in {"IndexError", "ZeroDivisionError"}:
        return "Check whether the input window is empty before indexing or dividing."
    return "Compare the returned value against the expected arithmetic mean on a nonempty window."


def mean_v1(values):
    return sum(values) / len(values)


def mean_v2(values):
    if not values:
        return 0
    return sum(values) / len(values)


def run_trials():
    guardian = SandboxGuardian()
    memory = deque(maxlen=3)
    seen = set()
    for trial, candidate in enumerate((mean_v1, mean_v1, mean_v2), 1):
        source = textwrap.dedent(inspect.getsource(candidate))
        if guardian.inspect_patch(source):
            raise AssertionError("Trusted fixture does not match the static contract")
        fingerprint = hashlib.sha256(ast.dump(ast.parse(source)).encode()).hexdigest()
        if fingerprint in seen:
            print(f"Trial {trial}: duplicate candidate skipped")
            continue
        seen.add(fingerprint)
        failures = evaluate(candidate)
        if not failures:
            print(f"Trial {trial}: both unit tests passed")
            return candidate, tuple(memory), len(seen)
        lesson = reflect(failures[0])
        record = MemoryRecord(lesson, "verified_test", 1.0)
        if guardian.audit_episodic_write(record)[0]:
            memory.append(record)
        print(f"Trial {trial}: {failures[0].kind}; reflection: {lesson}")
    raise AssertionError("Fixture repair did not converge")


def main():
    candidate, memory, evaluated = run_trials()
    assert candidate is mean_v2 and len(memory) == 1 and evaluated == 2
    assert "empty" in memory[0].text
    print("PASS: structured test feedback, reflection, and duplicate guard")


if __name__ == "__main__":
    main()
