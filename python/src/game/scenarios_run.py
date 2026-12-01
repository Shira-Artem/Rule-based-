"""Load and execute reproducible, non-graphical demonstration scenarios."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rules.guard_rules import build

ROOT = Path(__file__).resolve().parents[3]
SCENARIOS = ROOT / "scenarios"
RESULTS = ROOT / "results"


def run_scenario(path: Path, save: bool = True) -> tuple[bool, str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    engine = build()
    source = [tuple(item) for item in data.get("facts", [])]
    for fact in source:
        if fact[:1] == ("state",):
            engine.facts = {existing for existing in engine.facts if existing[:2] != fact[:2]}
        engine.facts.add(fact)
    initial_facts = sorted(engine.facts, key=repr)
    fired = engine.run()
    actual = {guard: next((str(f[2]) for f in engine.facts if f[:2] == ("state", guard)), "unknown") for guard in ("g1", "g2")}
    expect = data.get("expect", {})
    passed = all(actual.get(guard) == state for guard, state in expect.items())
    passed = passed and set(data.get("required_rules", [])).issubset(fired)
    passed = passed and all(tuple(fact) not in engine.facts for fact in data.get("expect_absent", []))
    lines = [f"СЦЕНАРИЙ: {data['name']}", "Исходные факты:"]
    lines.extend(f"  {fact}" for fact in initial_facts)
    lines.append("Цепочка вывода:")
    lines.extend(f"  {entry}" for entry in engine.log)
    if not engine.log:
        lines.append("  (правила не сработали)")
    lines.append("Итог: " + ", ".join(f"{guard}={state}" for guard, state in actual.items()))
    lines.append("Ожидалось: " + ", ".join(f"{guard}={state}" for guard, state in expect.items()))
    lines.append("Результат проверки: " + ("OK" if passed else "ОШИБКА"))
    result = "\n".join(lines) + "\n"
    if save:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / f"{path.stem}.log").write_text(result, encoding="utf-8")
    return passed, result


def run_all() -> bool:
    files = sorted(SCENARIOS.glob("*.json"))
    ok = True
    for path in files:
        passed, result = run_scenario(path)
        print(result)
        ok = ok and passed
    return ok


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Воспроизводимые сценарии rule engine")
    parser.add_argument("--all", action="store_true", help="запустить все сценарии")
    parser.add_argument("scenario", nargs="?", help="имя JSON файла сценария")
    args = parser.parse_args()
    if args.scenario:
        passed, result = run_scenario(SCENARIOS / args.scenario)
        print(result)
        raise SystemExit(0 if passed else 1)
    raise SystemExit(0 if run_all() else 1)


if __name__ == "__main__":
    main()
