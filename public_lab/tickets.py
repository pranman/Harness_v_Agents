"""Solver-facing briefs and reading lists. Line numbers refer to the unedited base."""

# Keep each ticket usable without the original issue, PR, tests or later commits.
# Additional source files can be browsed against exactly the same snapshot.
BRIEFS = {
    "hint": (
        "Correct the help hint in usage errors. A subcommand can claim -h as its "
        "host option. With -h and --help configured, a missing argument can then "
        "suggest a command that fails again. Recommend the longest working help "
        "name of this command, omit the hint if none exists and preserve the usage, "
        "command path and actual error.",
        {"exceptions.py": [(1, 94)], "core.py": [(1075, 1108)]},
    ),
    "switches": (
        "Repair feature switches sharing a destination. Declare --disable with "
        "flag_value=False followed by --enable with flag_value=True, default=True. "
        "Omitting both must yield True in either declaration order. Keep the winning "
        "value and its parameter source together. A more explicit source wins "
        "regardless of processing order. Within DEFAULT, an explicitly supplied "
        "default (including None or False) beats an inferred one. Otherwise the "
        "last contender at equal priority wins. An unfilled slot can still be "
        "filled. Support boolean and named modes, groups larger than two, repeated "
        "CLI switches, environment and default_map. Preserve unrelated options.",
        {"core.py": [(163, 201), (456, 474), (892, 917), (1252, 1286), (2152, 2221),
                     (2326, 2372), (2575, 2631), (2747, 2912), (2933, 2964), (3317, 3377)]},
    ),
    "maps": (
        "An option --point taking two integers gets '3 4' from default_map and "
        "fails instead of returning (3, 4). Make text supplied this way behave "
        "like environment text for parameters of non-unit arity. Handle options, "
        "arguments, composite types, variadic inputs, custom separators and callable "
        "map entries. Keep type conversion, arity validation, parameter sources "
        "and priority intact. Already structured values and single-value parameters "
        "must retain their current meaning.",
        {"core.py": [(725, 745), (2287, 2421), (2507, 2632), (3256, 3357), (3387, 3406)],
         "types.py": [(37, 144)]},
    ),
    "cleanup": (
        "A resource registered by Context.with_resource cannot distinguish a "
        "successful command from a failure. Make resources see the real exception "
        "type, instance and traceback on scope exit. Honor normal Python context "
        "manager suppression, including what outer resources see after one handles "
        "the exception. Respect reverse registration order, nested entry of the "
        "same context, deferred cleanup, explicit close, reuse and current-context "
        "stack balance. Do not change the public close() signature or return value.",
        {"core.py": [(1, 55), (428, 528), (572, 620)], "globals.py": [(1, 54)]},
    ),
    "variadic": (
        "Support defaults on a positional Argument with nargs=-1. A command with "
        "default=['one'] invoked with just -- should receive ('one',). Preserve "
        "the normal source order CLI, environment, default_map, declared default, "
        "and report the correct source when a value is supplied. Defaults may be "
        "iterables or factories. Convert each item, return a tuple, and use () for "
        "no items or None. Reject invalid typed items as bad parameters. Preserve "
        "required arguments, fixed arity and allocation to trailing positionals. "
        "Scope this change to arguments, without redesigning flags.",
        {"core.py": [(1189, 1210), (2076, 2169), (2232, 2426), (3079, 3109)],
         "parser.py": [(52, 109), (182, 211), (314, 323)]},
    ),
    "source": (
        "A custom ParamType converting a default observes no parameter source. "
        "An eager callback can also mistake a default for user input and overwrite "
        "existing application settings. During conversion and callbacks, including "
        "non-exposed parameters, get_parameter_source(name) must report the source "
        "of the value being processed. After parsing, retain the source of the "
        "winning value when switches compete for a slot. Preserve pre-populated "
        "context entries, including entries injected by a callback, and normal "
        "handling of absent values.",
        {"core.py": [(163, 201), (468, 480), (898, 923), (1258, 1292), (2338, 2524),
                     (2587, 2666), (3352, 3429)]},
    ),
    "wrapping": (
        "Colored help text wraps too early, sometimes splitting a terminal escape. "
        "A styled Usage: prefix can push [OPTIONS] to the next line even though "
        "it fits. Make Click's wrapping measure the visible width of styled body "
        "text, initial and subsequent indents, and truncation placeholders. Preserve "
        "the actual escape sequences, including when splitting a long word, "
        "and keep the same visible layout as for plain input. Use the existing "
        "Click interpretation of ANSI and character width. Keep paragraph mode, "
        "max_lines, whitespace and break_long_words behavior for plain text.",
        {"_textwrap.py": [(1, 51)], "formatting.py": [(1, 183)],
         "_compat.py": [(1, 50), (484, 490), (568, 574)]},
    ),
    "activation": (
        "An explicit environment variable containing 'off' activates a flag. "
        "Reconcile env input, flag_value, type and default. Boolean flags should "
        "parse their actual input with Click's boolean spellings, rejecting "
        "unrecognized text. For a string-valued flag, an exact match to flag_value "
        "activates it, as does a trimmed case-insensitive true spelling. A false "
        "spelling gives False converted to the parameter type. Other text falls "
        "back to the declared default. Empty environment entries count as absent. "
        "For omitted flags use the declared default, falling back to False for "
        "an ordinary unspecified or None default. On the CLI use the declared "
        "flag_value if set, otherwise a truthy default or True. Retain source "
        "precedence, auto environment prefixes and non-flag multi-value handling.",
        {"core.py": [(2268, 2286), (2359, 2383), (2533, 2663), (2912, 3033)],
         "types.py": [(661, 682)]},
    ),
    "callbacks": (
        "A parameter callback finds an internal unset sentinel in ctx.params "
        "for an earlier optional argument. Provide None for omitted values to "
        "callback code, including when reading through get_current_context(). "
        "Keep context identity and the callback return value. Outside the callback "
        "preserve the parser's distinction between unset and a real None. "
        "Callbacks may add, overwrite, clear or delete other entries. Keep those "
        "edits while restoring untouched internal state so later options can "
        "still populate an unfilled slot.",
        {"core.py": [(481, 531), (1219, 1253), (2294, 2445), (2508, 2572), (3268, 3283)],
         "globals.py": [(1, 54)]},
    ),
}
