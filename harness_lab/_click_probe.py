"""Executed only by the opt-in replay, inside a disposable source snapshot."""

import json
import sys


def main():
    sys.path.insert(0, ".")
    import click
    from click.testing import CliRunner

    runner = CliRunner()

    def run(command, args=(), data=""):
        result = runner.invoke(command, args, input=data)
        return [result.exit_code, result.stdout, result.stderr]

    @click.command()
    @click.argument("records", type=click.File("r"))
    def copy(records):
        for record in records:
            click.echo(record.rstrip("\n"))

    def question(hidden):
        @click.command()
        def ask():
            choice = click.prompt("Batch", default="daily", hide_input=hidden)
            click.echo(f"choice={choice}")

        # A default keeps old versions from waiting indefinitely at EOF.
        return [run(ask, data=data) for data in ("", "\n", "weekly\n")]

    def flags(kind):
        def pair(default):
            @click.command()
            @click.option("--trace", is_flag=True, type=kind, default=default)
            def launch(trace):
                click.echo(str(trace))

            return [run(launch), run(launch, ["--trace"])]

        return [pair(False), pair(True)]

    print(json.dumps({
        "files": [run(copy, ["-"], text) for text in ("red\nblue\n", "", "line one\n\nlast")],
        "visible": question(False),
        "hidden": question(True),
        "typed": flags(click.BOOL),
        "inferred": flags(None),
    }))


if __name__ == "__main__":
    main()
