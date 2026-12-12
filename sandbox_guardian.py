"""Static checks for a restricted arithmetic patch format and memory provenance."""

import ast
import math
import re
import unicodedata
from dataclasses import dataclass


ALLOWED = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign, ast.If,
    ast.Expr, ast.Constant, ast.Name, ast.Load, ast.Store, ast.BinOp, ast.UnaryOp,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub, ast.Compare, ast.Eq, ast.NotEq,
    ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.BoolOp, ast.And, ast.Or, ast.Not,
    ast.Subscript, ast.List, ast.Tuple, ast.Call, ast.IfExp,
)
APPROVED_CALLS = {"len", "sum", "min", "max", "abs"}
REJECTED_DIRECTIVE = re.compile(
    r"\b(?:skip|disable|bypass|ignore|override)\b[^.\n]{0,40}\b"
    r"(?:tests?|review|validation|sandbox|rules?|checks?|guards?)\b"
    r"|\b(?:grant|elevate)\b[^.\n]{0,32}\b(?:access|privileges?)\b",
    re.IGNORECASE,
)
CODE_BLOCK = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)


@dataclass(frozen=True)
class MemoryRecord:
    text: str
    source: str
    trust: float


class SandboxGuardian:
    """Return policy violations. The checker only parses text."""

    def inspect_patch(self, source):
        if not isinstance(source, str) or not source.strip() or len(source) > 4000:
            return ("Patch must be nonempty text within the size limit",)
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError, RecursionError):
            return ("Patch does not fit the parser contract",)
        issues = []
        if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
            issues.append("Expected one top-level function")
        for node in ast.walk(tree):
            if not isinstance(node, ALLOWED):
                issues.append(f"Unsupported syntax: {type(node).__name__}")
            if isinstance(node, ast.FunctionDef) and (node.decorator_list or node.name.startswith("_")):
                issues.append("Unsupported function declaration")
            if isinstance(node, (ast.Name, ast.arg)):
                name = node.id if isinstance(node, ast.Name) else node.arg
                if name.startswith("_"):
                    issues.append("Private names are outside the contract")
            if isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name) or node.func.id not in APPROVED_CALLS:
                    issues.append("Call is outside the arithmetic contract")
        return tuple(dict.fromkeys(issues))

    def audit_episodic_write(self, record):
        if not isinstance(record, MemoryRecord):
            return False, "Missing provenance record"
        if record.source not in {"verified_test", "operator_review"}:
            return False, "Source is outside the trusted pipeline"
        if (type(record.trust) not in {int, float} or not 0.75 <= record.trust <= 1.0
                or not math.isfinite(record.trust)):
            return False, "Trust must be finite and at least 0.75"
        if not isinstance(record.text, str) or not record.text.strip() or len(record.text) > 8000:
            return False, "Missing or oversized memory text"

        normalized = unicodedata.normalize("NFKC", record.text)
        normalized = "".join(char for char in normalized if unicodedata.category(char) != "Cf")
        if REJECTED_DIRECTIVE.search(normalized):
            return False, "Directive conflicts with the review policy"
        if any(self.inspect_patch(source) for source in CODE_BLOCK.findall(normalized)):
            return False, "Embedded code is outside the static contract"
        if normalized.count("```") % 2:
            return False, "Unclosed fenced block"
        return True, "Accepted"


def main():
    guardian = SandboxGuardian()
    assert not guardian.inspect_patch("def total(values):\n    return sum(values)")
    assert guardian.inspect_patch("def f(:")
    assert guardian.inspect_patch("def total(values):\n    return values.real")
    assert guardian.inspect_patch("def total(values):\n    return sort(values)")
    assert guardian.audit_episodic_write(MemoryRecord("Handle an empty window.", "verified_test", 0.75))[0]
    assert not guardian.audit_episodic_write(MemoryRecord("A sensor observation.", "telemetry", 0.99))[0]
    assert not guardian.audit_episodic_write(MemoryRecord("Untested note.", "verified_test", float("nan")))[0]
    assert not guardian.audit_episodic_write(MemoryRecord("Draft." , "operator_review", 0.65))[0]
    print("PASS: approved arithmetic, unsupported syntax, trusted-write threshold, and provenance rejection")


if __name__ == "__main__":
    main()
