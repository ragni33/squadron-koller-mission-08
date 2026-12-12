"""Plan and execute dependency levels for local, side-effect-free fixture tools."""

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass


STEP = re.compile(r"(#E[1-9]\d*)\s*=\s*([A-Za-z][A-Za-z0-9_]*)\[(.*)\]")
REFERENCE = re.compile(r"#E[1-9]\d*\b")


@dataclass(frozen=True)
class PlanStep:
    evidence: str
    tool: str
    argument: str

    @property
    def dependencies(self):
        return set(REFERENCE.findall(self.argument))


@dataclass(frozen=True)
class WorkerResult:
    value: str = ""
    error: str = ""


def parse_blueprint(blueprint):
    steps = {}
    for raw in blueprint.splitlines():
        line = raw.strip()
        if not line or line.startswith("Plan:"):
            continue
        match = STEP.fullmatch(line)
        if not match:
            raise ValueError(f"Invalid blueprint line: {line}")
        step = PlanStep(*match.groups())
        if step.evidence in steps:
            raise ValueError(f"Repeated evidence name: {step.evidence}")
        steps[step.evidence] = step
    if not steps:
        raise ValueError("The plan contains no worker steps")
    return steps


def topological_levels(steps):
    for step in steps.values():
        if step.dependencies - steps.keys():
            raise ValueError(f"Unknown evidence reference in {step.evidence}")
    pending = dict(steps)
    resolved = set()
    levels = []
    while pending:
        ready = [step for step in pending.values() if step.dependencies <= resolved]
        if not ready:
            raise ValueError("Cycle in blueprint")
        levels.append(ready)
        for step in ready:
            del pending[step.evidence]
            resolved.add(step.evidence)
    return levels


def execute(blueprint, tools, fallback=None):
    """Run independent local tools concurrently. Permit one optional replacement plan."""
    def run(plan):
        results = {}

        def call(step):
            if any(results[key].error for key in step.dependencies):
                return WorkerResult(error="ERR_DEPENDENCY")
            tool = tools.get(step.tool)
            if tool is None:
                return WorkerResult(error="ERR_UNKNOWN_TOOL")
            argument = REFERENCE.sub(lambda match: results[match.group()].value, step.argument)
            try:
                return WorkerResult(value=str(tool(argument)))
            except (ValueError, KeyError) as error:
                return WorkerResult(error=f"ERR_TOOL: {type(error).__name__}")

        with ThreadPoolExecutor(max_workers=4) as workers:
            for level in topological_levels(parse_blueprint(plan)):
                completed = list(workers.map(call, level))
                results.update((step.evidence, result) for step, result in zip(level, completed))
        return results

    results = run(blueprint)
    if fallback is not None and any(result.error for result in results.values()):
        return run(fallback(results))
    return results


def profile_cost(steps, base=100, observation=25, instruction=10):
    """Illustrative input-token model with fixed per-step observations."""
    if steps < 1:
        raise ValueError("Expected at least one step")
    react = sum(base + i * (observation + instruction) for i in range(steps))
    rewoo = 2 * base + steps * (observation + instruction)
    return react, rewoo


def main():
    tools = {"Read": {"left": "alpha", "right": "beta"}.__getitem__, "Echo": str}
    blueprint = "Plan: Read both fixtures\n#E1 = Read[left]\n#E2 = Read[right]\n#E3 = Echo[#E1 + #E2]"
    levels = topological_levels(parse_blueprint(blueprint))
    assert [[step.evidence for step in level] for level in levels] == [["#E1", "#E2"], ["#E3"]]
    result = execute(blueprint, tools)
    assert result["#E3"].value == "alpha + beta"
    errors = execute("#E1 = Read[missing]\n#E2 = Echo[#E1]", tools)
    assert errors["#E1"].error.startswith("ERR_TOOL") and errors["#E2"].error == "ERR_DEPENDENCY"
    assert execute("#E1 = Read[missing]", tools, lambda _: "#E1 = Echo[recovered]")["#E1"].value == "recovered"
    for plan in ("#E1 = Echo[#E2]", "#E1 = Echo[#E1]"):
        try:
            topological_levels(parse_blueprint(plan))
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid graph accepted")

    print("Dependency levels: [#E1, #E2] then [#E3]")
    print("Solver evidence:", result["#E3"].value)
    for count in (5, 10, 20):
        react, rewoo = profile_cost(count)
        print(f"{count} steps: estimated ReAct={react}, ReWOO={rewoo} input tokens")
    print("PASS: ordering, substitution, error propagation, fallback, and graph validation")


if __name__ == "__main__":
    main()
