"""Guest observations. Only the selected function and its inputs enter each guest.

These functions are transported as source. They never import or execute a
candidate on the host. Neither expected values nor test verdicts go to WASI.
"""

import inspect


def hint(names, claimed, enabled=True):
    import click
    from io import StringIO

    parent = click.Context(click.Group("cli"), info_name="cli", help_option_names=names)
    params = [click.Option([name, f"value_{i}"]) for i, name in enumerate(claimed)]
    command = click.Command("child", params=params, add_help_option=enabled)
    ctx = click.Context(command, parent=parent, info_name="child")
    out = StringIO()
    click.UsageError("missing", ctx).show(out)
    return out.getvalue().splitlines()


def switches(flags, args=(), env=None, mapping=None):
    import click
    import os

    os.environ = dict(env or {})
    params = []
    for i, spec in enumerate(flags):
        value, *default = spec
        kw = {"default": default[0]} if default else {}
        params.append(click.Option([f"--f{i}", "mode"], flag_value=value,
                                   envvar=f"VAR{i}", **kw))
    cmd = click.Command("cli", params=params)
    with cmd.make_context("cli", list(args), default_map=mapping) as ctx:
        return ctx.params["mode"], ctx.get_parameter_source("mode").name


def maps(kind, value, args=(), env=None):
    import click
    import os

    class Colon(click.ParamType):
        name = "parts"
        envvar_list_splitter = ":"

        def convert(self, value, param, ctx):
            return value.upper()

    os.environ = {} if env is None else {"POINT": env}
    kinds = {
        "ints": dict(nargs=2, type=int),
        "triple": dict(nargs=3, type=float),
        "pair": dict(type=(str, int)),
        "colon": dict(type=Colon(), nargs=2),
        "text": dict(type=str),
        "words": dict(nargs=-1),
        "argument": dict(nargs=2, type=int),
        "factory": dict(nargs=2, type=int),
        "repeat": dict(multiple=True),
    }
    if kind in ("words", "argument"):
        param = click.Argument(["point"], envvar="POINT", **kinds[kind])
    else:
        param = click.Option(["--point"], envvar="POINT", **kinds[kind])
    cmd = click.Command("cli", params=[param])
    mapping = {"point": (lambda: value) if kind == "factory" else value}
    with cmd.make_context("cli", list(args), default_map=mapping) as ctx:
        return ctx.params["point"], ctx.get_parameter_source("point").name


def cleanup(handlers, mode):
    import click

    events = []
    error = RuntimeError("abort")
    ctx = click.Context(click.Command("cli"))

    class Resource:
        def __init__(self, index):
            self.index = index

        def __enter__(self):
            return self

        def __exit__(self, typ, value, tb):
            active = (typ is RuntimeError, value is error, tb is not None)
            status = "failure" if all(active) else "clean" if not any(active) else "incomplete"
            events.append((self.index, status))
            return handlers[self.index]

    try:
        with ctx.scope():
            for i in range(len(handlers)):
                ctx.with_resource(Resource(i))
            if mode == "nested":
                with ctx:
                    ctx.call_on_close(lambda: events.append("callback"))
                events.append("after nested")
            if mode == "close":
                events.append(ctx.close())
            elif mode == "defer":
                with ctx.scope(cleanup=False):
                    ctx.with_resource(Resource(0))
                events.append("after defer")
            if mode in ("fail", "nested", "reuse"):
                raise error
    except RuntimeError as exc:
        events.append("propagated" if exc is error else "changed")
    if mode == "reuse":
        with ctx:
            ctx.with_resource(Resource(0))
    return events, click.get_current_context(silent=True) is None


def variadic(default, args=(), env=None, mapping=None, kind="many"):
    import click
    import os

    os.environ = {} if env is None else {"ITEMS": env}
    kw = {"type": int, "nargs": 2 if kind == "fixed" else -1}
    if kind == "required":
        kw["required"] = True
    if kind == "factory":
        kw["default"] = lambda: default
    elif kind not in ("absent", "required"):
        kw["default"] = default
    if kind == "environment":
        kw["envvar"] = "ITEMS"
    params = [click.Argument(["items"], **kw)]
    if kind == "tail":
        params.append(click.Argument(["destination"]))
    cmd = click.Command("cli", params=params)
    with cmd.make_context("cli", list(args), default_map=mapping) as ctx:
        return (ctx.params["items"], ctx.params.get("destination"),
                ctx.get_parameter_source("items").name if ctx.params["items"] else None)


def source(kind, args=(), env=None, mapping=None):
    import click
    import os

    os.environ = {} if env is None else {"APP_MODE": env}
    seen = []

    def origin(ctx):
        current = ctx.get_parameter_source("mode")
        return current.name if current is not None else None

    def record(ctx, param, value):
        seen.append(origin(ctx))
        return value

    class Reader(click.ParamType):
        name = "reader"

        def convert(self, value, param, ctx):
            return record(ctx, param, value)

    def inject(ctx, param, value):
        ctx.params["mode"] = "manual"

    if kind in ("shared", "winner"):
        params = [click.Option(["--on", "mode"], flag_value=True, envvar="APP_MODE"),
                  click.Option(["--off", "mode"], flag_value=False,
                               callback=record if kind == "shared" else None)]
    elif kind == "eager":
        params = [click.Option(["--mode/--no-mode"], expose_value=False,
                               is_eager=True, default=False, callback=record)]
    elif kind == "inject":
        params = [click.Option(["--first"], is_eager=True, expose_value=False,
                               callback=inject), click.Option(["--mode"], default="plain")]
    else:
        params = [click.Option(["--mode"], type=Reader(), envvar="APP_MODE",
                               **({} if kind == "empty" else {"default": "plain"}))]
    with click.Command("cli", params=params).make_context(
        "cli", list(args), default_map=mapping
    ) as ctx:
        return seen, ctx.params.get("mode"), origin(ctx)


def wrapping(kind, text, width, initial="", subsequent=""):
    import click
    from click._textwrap import TextWrapper

    if kind == "usage":
        fmt = click.HelpFormatter(width=width)
        fmt.write_usage("cli", text, prefix=initial)
        return fmt.getvalue()
    if kind in ("truncate", "whole"):
        wrapper = TextWrapper(width=width, initial_indent=initial,
                              subsequent_indent=subsequent,
                              max_lines=1 if kind == "truncate" else None,
                              placeholder="\x1b[32m!\x1b[0m",
                              break_long_words=kind != "whole")
        return wrapper.fill(text)
    return click.formatting.wrap_text(text, width, initial, subsequent,
                                      preserve_paragraphs=kind == "paragraph")


def activation(kind, env=None, args=(), default=False, value="fast"):
    import click
    import os

    os.environ = {} if env is None else {"APP_MODE": env}
    kw = {"envvar": "APP_MODE"} if kind != "auto" else {}
    if kind == "pair":
        kw.update(type=int, nargs=2, multiple=True)
    else:
        kw.update(is_flag=True, type=bool if kind == "boolean" else str, default=default)
        if kind not in ("plain", "boolean"):
            kw["flag_value"] = value
    cmd = click.Command("cli", params=[click.Option(["--mode"], **kw)])
    with cmd.make_context("cli", list(args), auto_envvar_prefix="APP") as ctx:
        return ctx.params["mode"], ctx.get_parameter_source("mode").name


def callbacks(action, args=()):
    import click
    from click._utils import UNSET

    events = []

    def view(ctx):
        return {k: ("unset" if v is UNSET else v) for k, v in sorted(ctx.params.items())}

    class Observer(click.Option):
        def process_value(self, ctx, value):
            result = super().process_value(ctx, value)
            events.append(view(ctx))
            return result

    def modify(ctx, param, value):
        events.append((click.get_current_context() is ctx, value, view(ctx)))
        if action == "write":
            ctx.params.update(left="edited", added="new")
        if action == "update":
            ctx.params["right"] = 0
        if action == "delete":
            del ctx.params["left"]
        if action == "clear":
            ctx.params["prior"] = None
        return "result"

    params = [click.Argument(["left"], required=False), click.Option(["--right"]),
              click.Option(["--prior"], default="ready"),
              Observer(["--observe"], callback=modify)]
    if action == "fill":
        params.append(click.Option(["--other", "right"], default="later"))
    cmd = click.Command("cli", params=params)
    with cmd.make_context("cli", list(args)) as ctx:
        return events, view(ctx)


def driver(task_id: str, inputs: list[tuple]) -> str:
    """Report an exception class as an observation, never as an automatic success."""
    function = globals()[task_id]
    return inspect.getsource(function) + f"""
import json
observations = []
for args in {inputs!r}:
    try:
        result = repr({function.__name__}(*args))
    except Exception as exc:
        result = 'raises ' + type(exc).__name__
    observations.append(result)
print(json.dumps(observations))
"""
