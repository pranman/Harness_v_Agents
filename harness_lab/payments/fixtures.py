"""Read pristine inputs. Editing a returned copy never changes the fixtures."""

from pathlib import Path

DIRECTORY = Path(__file__).with_name("fixtures")


def starting_files(*, late: bool = False) -> dict[str, str]:
    names = ["checkout.py", "renewal.py", "exceptions.py"]
    if late:
        names.append("late.py")
    return {name: (DIRECTORY / name).read_text(encoding="utf-8") for name in names}
