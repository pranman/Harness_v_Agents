"""Driver source for the disposable Python guest. Do not import or execute tests here."""


def program(tests: str) -> str:
    # Escaping as a Python string keeps even an ill-formed module out of the
    # driver itself. Parse, compile, instrument and execute *inside* WASI.
    return "source = " + ascii(tests) + "\n" + _DRIVER


_DRIVER = r'''
import ast
import contextlib
import io
import json
import os
import sys


def result(name, status, detail):
    text = output.getvalue()[:180]
    return dict(name=name, status=status,
                detail=(detail + ("\n" + text if text else ""))[:500])


def describe(exc):
    tb = exc.__traceback__
    where = ""
    while tb:
        if tb.tb_frame.f_code.co_filename == "authored.py":
            number = tb.tb_lineno
            where = "line %d: %s | " % (number, source.split("\n")[number-1].strip()[:160])
        tb = tb.tb_next
    return where + type(exc).__name__ + ": " + str(exc)[:280]


def profile(frame, event, arg):
    global called
    if (not called and event == "call" and frame.f_code.co_name != "<module>"
            and frame.f_code.co_filename.startswith("/work/source.zip/click/")):
        called = True


def observe(value, constant):
    global asserted, failed
    verdict = bool(value)
    if not constant or not verdict:
        asserted = True
    failed = not verdict
    return verdict


class Assertions(ast.NodeTransformer):
    def visit_Assert(self, node):
        # Preserve lazy messages and evaluate the test expression just once.
        # A literal "assert True" alone cannot qualify a test.
        node.test = ast.Call(ast.Name("_record_assertion_", ast.Load()),
                             [node.test, ast.Constant(isinstance(node.test, ast.Constant))], [])
        return node


def suite():
    global called, asserted, failed
    import click
    import click.testing
    parsed = ast.parse(source, "authored.py")
    names = []
    for fn in parsed.body:
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name.startswith("test_"):
            args = fn.args
            if (not isinstance(fn, ast.FunctionDef) or fn.name in names or len(fn.name) > 96
                    or fn.decorator_list or args.args or args.posonlyargs or args.kwonlyargs
                    or args.vararg or args.kwarg):
                return [result("<suite>", "invalid", "Use unique undecorated def test_name(): functions with no arguments.")]
            names.append(fn.name)
    if not 1 <= len(names) <= 8:
        return [result("<suite>", "invalid", "Define 1 to 8 top-level test_ functions.")]
    namespace = dict(__name__="authored", _record_assertion_=observe)
    module = ast.fix_missing_locations(Assertions().visit(parsed))
    exec(compile(module, "authored.py", "exec"), namespace)
    rows = []
    for name in names:
        env = dict(os.environ)
        output.seek(0)
        output.truncate()
        called = asserted = failed = False
        status, detail = "pass", ""
        try:
            sys.setprofile(profile)
            namespace[name]()
        except BaseException as exc:
            status = "assertion" if isinstance(exc, AssertionError) and failed else "error"
            detail = describe(exc)
        finally:
            sys.setprofile(None)
            os.environ.clear()
            os.environ.update(env)
        if status != "error" and not (called and asserted):
            status = "invalid"
            detail = "Test must exercise Click and reach a plain Python assert. " + detail
        rows.append(result(name, status, detail))
    return rows


output = io.StringIO()
with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
    try:
        rows = suite()
    except BaseException as exc:
        rows = [result("<suite>", "invalid", describe(exc))]
print(json.dumps(rows))
'''
