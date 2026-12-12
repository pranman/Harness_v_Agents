"""Two deliberately imperfect repairs per ticket, for post-submission tests only."""

from hashlib import sha256
import json
from typing import NamedTuple

from public_lab.snapshots import Inconclusive, snapshot


class Edit(NamedTuple):
    file: str
    line: int
    before: str
    after: str
    sha256: str  # Entire resulting source bundle, serialized like the upstream pins.


# One independent edit to each upstream fix. See VARIANTS.md for the behavior
# that distinguishes each one and the checks used to validate the panel.
EDITS = {
    "switches": {
        "partial": Edit(
            "core.py", 2653,
            "or (same_source and not auto_would_downgrade_explicit)",
            "or (same_source and not existing_default_explicit)",
            "2dbef180dfb6d12880b90b1ba253675c9b964bddd580ed2fba5dc2271021c4f1",
        ),
        "regression": Edit(
            "core.py", 2357,
            "if value is not UNSET",
            "if value is not UNSET and value",
            "647de00a891b3327cecd2781ad28599c962af7f9a43269fa0c6caf0a68ddb54e",
        ),
    },
    "maps": {
        "partial": Edit(
            "core.py", 2362,
            "value = self.type.split_envvar_value(value)",
            "value = value.split()",
            "6b5e86e032b76a25eb6baecea3525d49523d54fbf6c8672f3f74e71661cbabf8",
        ),
        "regression": Edit(
            "core.py", 2361,
            "if isinstance(value, str) and self.nargs != 1:",
            "if isinstance(value, str):",
            "9b1b09c1c829e27f7bbac6f645860c972bce638933e75fba2b36454a6c9503eb",
        ),
    },
    "cleanup": {
        "partial": Edit(
            "core.py", 493,
            "return exit_result",
            "return exit_result or exc_type is not None",
            "31f5d728d36ba7d012970f6a6b5a82a5065b7262591f030bdb42ee21e408322a",
        ),
        "regression": Edit(
            "core.py", 621,
            "self._close_with_exception_info(None, None, None)",
            "return self._close_with_exception_info(None, None, None)",
            "05e7aea40b7052def9610ab9d45156019f87d66dfea5399de18cdee504a65782",
        ),
    },
    "variadic": {
        "partial": Edit(
            "core.py", 2288,
            "default_value = self.get_default(ctx)",
            "default_value = self.default",
            "ccb84ac5439bb2d07c10749b2e753bac1fba104a0c1e7d91c2224e0f051b9dc9",
        ),
        "regression": Edit(
            "core.py", 2364,
            "if (self.nargs != 1 or self.multiple) and value == ():",
            "if self.multiple and value == ():",
            "d2c952b6d7401268909001da158a8adc095aa7c42717420c560e73259cc46279",
        ),
    },
    "source": {
        "partial": Edit(
            "core.py", 2615,
            "ctx.set_parameter_source(self.name, source)",
            "if self.expose_value: ctx.set_parameter_source(self.name, source)",
            "7869494ef259f80cc955e55e267bae31c7fa38494da218e763dcec0dd01fa5df",
        ),
        "regression": Edit(
            "core.py", 2646,
            "slot_empty = existing_value is UNSET",
            "slot_empty = existing_source is None",
            "2cf68a968976297d9fce7a26c6b2189a4e832084747b86048c94a60e10efd2aa",
        ),
    },
    "wrapping": {
        "partial": Edit(
            "_textwrap.py", 59,
            "cut = _truncate_visible(last, space_left)",
            "cut = last[:space_left]",
            "08861581f08188897e7d77e856f1310b780330fb25bb444bd268951d3d12f8fb",
        ),
        "regression": Edit(
            "_textwrap.py", 57,
            "if self.break_long_words:",
            "if self.break_long_words or not cur_line:",
            "6f035056edde3d71d5e49d7e680afa47e64cc39e79801965574e0077bf6e3ca8",
        ),
    },
    "activation": {
        "partial": Edit(
            "core.py", 3015,
            "return types.BoolParamType.str_to_bool(rv)",
            "return types.BoolParamType.str_to_bool(rv) or None",
            "08ad49395b22662a8bfd2a05b207b022f44b84e9570e3a5544d31daf983e5522",
        ),
        "regression": Edit(
            "types.py", 710,
            "return BoolParamType.bool_states.get(value.strip().lower())",
            "return BoolParamType.bool_states.get(value.strip())",
            "c1d51bd604ed4b7ba32614eb58c3a1840f1b03713b876727fa2faba572d40253",
        ),
    },
    "callbacks": {
        "partial": Edit(
            "core.py", 2471,
            "if k in ctx.params and ctx.params[k] is None",
            "if k in ctx.params",
            "3933ce0b8965bb0114c987bdc69e9e5d14d095cf4eeb54779427321b4800b121",
        ),
        "regression": Edit(
            "core.py", 2448,
            "value = self.callback(ctx, self, value)",
            "self.callback(ctx, self, value)",
            "e24c381d1d5d362c52d69db9ea13c0fd716ec21a1972e1cc55d7cf3bbb859522",
        ),
    },
}


def variants(task: str) -> dict[str, dict[str, str]]:
    """Derive both complete source bundles from the same verified upstream fix."""
    edits = EDITS[task]
    fixed = snapshot(task, "fixed")
    bundles = {}
    for kind, edit in edits.items():
        path = "click/" + edit.file
        lines = fixed[path].split("\n")
        line = lines[edit.line - 1]
        if line.lstrip() != edit.before:
            raise Inconclusive(f"unexpected source at {task} {path}:{edit.line}")
        lines[edit.line - 1] = line.removesuffix(edit.before) + edit.after
        files = {**fixed, path: "\n".join(lines)}
        if sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() != edit.sha256:
            raise Inconclusive(f"variant digest mismatch for {task} {kind}")
        bundles[kind] = files
    return bundles
