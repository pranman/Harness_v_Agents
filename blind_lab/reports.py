"""Only these adapted descriptions cross the repair boundary. See REPORTS.md."""

REPORTS = {
    "hint": (
        "My group accepts both -h and --help for help. Its foo subcommand uses -h for an "
        "option that takes a value, and has a required argument. Running cli foo with no "
        "argument tells me to try cli foo -h for help. Following that advice just produces "
        "another error about a missing option value. The suggestion should work. "
        "Running cli foo --help does show the help."
    ),
    "switches": (
        "I have two options on a command, declared in this order above the function. "
        "The first is @click.option('--without-xyz', 'enable_xyz', flag_value=False) "
        "and the second is @click.option('--with-xyz', 'enable_xyz', flag_value=True, "
        "default=True). When I supply neither flag the command gets False even though "
        "I explicitly picked the enabled state as the default. I expect True."
    ),
    "maps": (
        "An eager option callback loads my settings into ctx.default_map. One setting "
        "is for --general-foo, an option taking two values (nargs=2). With the setting "
        "general_foo='hello foo', leaving --general-foo off the command line gives a "
        "validation error. I expect the command to get the same pair of strings as "
        "when I type --general-foo hello foo."
    ),
    "cleanup": (
        "My command group opens a transaction using ctx.with_resource. A subcommand "
        "raises an exception, yet my transaction manager commits. Its __exit__ sees "
        "three None values as if the operation had succeeded. With an ordinary with "
        "statement the manager sees the exception and can roll back. I expect it to "
        "see the failure through Click as well."
    ),
    "variadic": (
        "I want a positional argument that accepts any number of files and uses a "
        "default if none are supplied. Declaring @click.argument('files', nargs=-1, "
        "default=['arg1']) raises TypeError before I can run the command. Invoking "
        "the command with just -- should give it arg1 as the default file."
    ),
    "source": (
        "I have a custom click.ParamType. Inside convert I call "
        "ctx.get_parameter_source(param.name) to find out where the value came from. "
        "It used to distinguish an option's default from an explicit command-line "
        "value. Now both give me None. I need to be able to tell them apart during "
        "conversion again."
    ),
    "wrapping": (
        "Adding ANSI colours to the text in my command's help makes lines wrap too "
        "early. Nothing about the visible text or terminal width has changed. I want "
        "to keep the styling and see the same line breaks as for the plain text."
    ),
    "activation": (
        "My command has @click.option('--dry-run/--no-dry-run', default=False, "
        "envvar='DRY_RUN'). I set DRY_RUN=false and run the command with no arguments. "
        "It receives the boolean True for dry_run. I expect False."
    ),
    "callbacks": (
        "My hello subcommand declares an optional positional argument you, then "
        "--you-too and --yall. The last option has a callback. When I run hello with "
        "no arguments the callback gets None for its own value, but the you and "
        "you_too entries it reads from ctx.params both contain Sentinel.UNSET. "
        "I expect to see None there too."
    ),
}
