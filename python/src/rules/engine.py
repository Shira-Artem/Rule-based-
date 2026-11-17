"""Small production-rule engine with priority conflict resolution."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, TypeAlias

Fact: TypeAlias = tuple[object, ...]
Condition = Callable[[set[Fact]], bool]
Action = Callable[[set[Fact]], None]


@dataclass(frozen=True)
class Rule:
    name: str
    condition: Condition
    action: Action
    priority: int
    explanation: str


@dataclass
class Engine:
    """Forward chaining: fire the highest-priority applicable rule, then re-match."""

    rules: list[Rule] = field(default_factory=list)
    facts: set[Fact] = field(default_factory=set)
    log: list[str] = field(default_factory=list)

    def add(self, rule: Rule) -> None:
        self.rules.append(rule)

    def assert_fact(self, *fact: object) -> None:
        self.facts.add(tuple(fact))

    def retract(self, *fact: object) -> None:
        self.facts.discard(tuple(fact))

    def run(self, max_firings: int = 100) -> list[str]:
        fired: list[str] = []
        blocked: set[tuple[str, frozenset[Fact]]] = set()
        for _ in range(max_firings):
            match = next(
                (
                    rule
                    for rule in sorted(self.rules, key=lambda item: -item.priority)
                    if rule.condition(self.facts) and (rule.name, frozenset(self.facts)) not in blocked
                ),
                None,
            )
            if match is None:
                break
            before = set(self.facts)
            match.action(self.facts)
            if before == self.facts:
                blocked.add((match.name, frozenset(before)))
                continue
            fired.append(match.name)
            added = sorted(self.facts - before, key=repr)
            removed = sorted(before - self.facts, key=repr)
            delta = ", ".join([f"+{item}" for item in added] + [f"-{item}" for item in removed])
            self.log.append(f"{match.name} [P{match.priority}]: {match.explanation} → {delta}")
        else:
            self.log.append(f"STOP: достигнут лимит вывода ({max_firings})")
        return fired
