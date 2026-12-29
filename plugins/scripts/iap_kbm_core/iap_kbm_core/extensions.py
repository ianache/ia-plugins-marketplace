"""Explicit, in-process validator extensions; no dynamic imports from YAML."""
from dataclasses import dataclass
from typing import Protocol, Tuple
from types import MappingProxyType
from collections.abc import Mapping


def freeze(value):
    if isinstance(value, Mapping):
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze(v) for v in value)
    return value


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str


@dataclass(frozen=True)
class ValidationContext:
    gate: str
    plan: Mapping
    scope: Mapping

    def __post_init__(self):
        object.__setattr__(self, "plan", freeze(self.plan))
        object.__setattr__(self, "scope", freeze(self.scope))


class Validator(Protocol):
    def __call__(self, context: ValidationContext) -> Tuple[ValidationIssue, ...]: ...


class ValidatorRegistry:
    def __init__(self):
        self._validators = {}

    def register(self, name: str, validator: Validator):
        if not name or name in self._validators or not callable(validator):
            raise ValueError("Invalid or duplicate validator: " + name)
        self._validators[name] = validator

    def validate(self, names, context):
        issues = []
        for name in names:
            if name not in self._validators:
                issues.append(ValidationIssue("unknown-validator", name))
                continue
            try:
                result = tuple(self._validators[name](context))
                if not all(isinstance(x, ValidationIssue) for x in result):
                    raise TypeError("Invalid validator result")
                issues.extend(result)
            except Exception as exc:
                issues.append(ValidationIssue("validator-failed", name + ": " + type(exc).__name__))
        return tuple(issues)
