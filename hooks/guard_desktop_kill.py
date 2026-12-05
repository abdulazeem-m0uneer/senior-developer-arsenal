#!/usr/bin/env python3
"""Killing or restarting the desktop, the session or the editor, for guard_lessons' opt-in `desktop-kill` rule.

Usage: text = guard_desktop_kill.problem(command, entry, commands)  # None, or the refusal text
A dark screen is a power-save state first, and a killed compositor, session manager or editor takes every window
and unsaved file with it. Refused: kill, pkill, killall, and pgrep or pidof fed into kill or xargs kill, aimed by name
(or by a -f pattern that would match one) at a compositor or shell (gnome-shell, mutter, kwin, plasmashell, sway,
Hyprland, i3, Xorg ...), a session or login manager (gnome-session, systemd-logind, gdm and its session workers, sddm,
lightdm, xfce4-session, ksmserver) or an editor (code, code-oss, codium, cursor, windsurf, VS Code helpers and its
profile path); systemctl restart, stop or kill of display-manager, those names, gnome-shell*, plasma-*, user@, getty@
and graphical units (option values such as -H host skipped); loginctl terminate-session, kill-session, terminate-user
and kill-user. Also behind sudo, env, setsid, busybox, nice, timeout and inside sh -c; pgrep through head, grep, sort
and other filters into xargs kill.
Passes: kill of a numeric pid or a pid file's content (cannot be judged), killing other programs, signal 0 (a check),
pgrep or pidof alone (a read), kill next to an unrelated pgrep, systemctl status, text in quotes or a here-document,
`code --version`.
Not covered: a name held in a variable, a script file, a for loop over pgrep, names fed to xargs pkill, flock, su -c
and systemd-run wrappers, a line over MAX_CHARS.
Refused though not piped: `pgrep NAME; xargs kill` (the parsed commands carry no pipe, only their order), and a desktop
pgrep anywhere after a `kill $(pgrep ...)` on the same line.
Standard library only, string work only.
"""
import re

import guard_destructive as shell

COMPOSITORS = ("gnome-shell", "mutter", "kwin_wayland", "kwin_x11", "plasmashell", "labwc", "budgie-panel",
               "budgie-wm", "budgie-daemon", "sway", "Hyprland", "weston", "wayfire", "river", "Xwayland", "Xorg", "X",
               "i3", "openbox", "xfwm4", "marco", "cinnamon", "niri", "cosmic-comp", "startplasma-wayland")
SESSIONS = ("gnome-session", "gnome-session-binary", "gnome-session-ctl", "systemd-logind", "gdm", "gdm3",
            "gdm-wayland-session", "gdm-x-session", "gdm-session-worker", "sddm", "lightdm", "xfce4-session",
            "ksmserver")
EDITORS = ("code", "code-insiders", "code-oss", "codium", "vscodium", "cursor", "windsurf")
NAMES = frozenset(COMPOSITORS + SESSIONS + EDITORS)
# what `pkill -f` is matched against: the name alone, as a path, and VS Code's helper and profile paths
COMMAND_LINES = tuple(line for name in sorted(NAMES) for line in (name, f"/usr/bin/{name}")) + (
    "/usr/share/code/code --type=renderer", "/usr/share/code/code --type=zygote",
    "/usr/share/code/resources/app/extensions/node_modules/vscode-x --user-data-dir=/home/u/.config/Code")
RUNNERS = frozenset(("setsid", "busybox"))
LOOKUPS = frozenset(("pgrep", "pidof"))
# options that take a value, per program (pidof: -s and -x are switches, -o takes the pids to omit)
WITH_VALUE = {
    "pgrep": frozenset(("-u", "-U", "-g", "-G", "-P", "-s", "-t", "-F")),
    "pkill": frozenset(("-u", "-U", "-g", "-G", "-P", "-s", "-t", "-F")),
    "killall": frozenset(("-u", "-s", "-o", "-y")),
    "pidof": frozenset(("-o",)),
}
SYSTEMCTL_VALUES = frozenset(("-H", "-M", "-t", "-p", "-n", "-o", "-s", "--host", "--machine", "--type",
                              "--property", "--lines", "--output", "--signal", "--kill-whom", "--state"))
XARGS_VALUES = frozenset(("-I", "-L", "-n", "-P", "-s", "-d", "-E", "-a", "--max-args", "--max-procs",
                          "--delimiter", "--arg-file", "--replace", "--max-lines", "--max-chars", "--eof"))
FILTERS = frozenset(("head", "tail", "grep", "sort", "uniq", "awk", "sed", "cut", "tr"))  # pass pids along a pipe
UNIT_VERBS = frozenset(("restart", "try-restart", "reload-or-restart", "try-reload-or-restart", "stop", "kill"))
SESSION_VERBS = frozenset(("terminate-session", "kill-session", "terminate-user", "kill-user"))
UNIT_SUFFIX = re.compile(r"\.(?:service|socket|target|scope|slice)$")
UNIT_PREFIXES = ("gnome-shell", "plasma-", "plasmashell", "org.gnome.shell", "user@", "getty@", "graphical")
SUBSTITUTED = re.compile(r"\bkill\b[^;&|\n]*(?:\$\(|`)\s*(?:sudo\s+)?(?:pgrep|pidof)\b")
DESKTOP_UNITS = frozenset(name.lower() for name in COMPOSITORS + SESSIONS if len(name) > 1)
KEYWORDS = re.compile(r"kill|pgrep|pidof|systemctl|loginctl")
MAX_CHARS = 8192  # without here-documents; a longer line passes: reading its words is quadratic
REASON = ("desktop, session and editor processes are never killed or restarted by an agent: a dark screen is a "
          "power-save state first. Read the session leader's process tree (loginctl, ps --ppid) and the output power "
          "state (wlopm, wlr-randr), then ask the user.")


def operands(name, args):
    """(flags, the words that name or match processes): options and their values left out."""
    flags, words, index = set(), [], 0
    while index < len(args):
        word = args[index]
        index += 1
        if word.startswith("--"):
            flags.add(word.partition("=")[0])
        elif word.startswith("-") and len(word) > 1:
            flags.update(word[1:])
            if word in WITH_VALUE.get(name, ()):
                index += 1
        else:
            words.append(word)
    return flags, words


def matches(pattern, text, exact):
    """Whether the process pattern (a regular expression, else plain text) matches the text."""
    try:
        return bool(re.fullmatch(pattern, text) if exact else re.search(pattern, text))
    except re.error:
        return pattern == text if exact else pattern in text


def aims_at_desktop(name, args):
    """Whether pkill, killall, pgrep or pidof with these arguments names a desktop, session or editor process."""
    flags, words = operands(name, args)
    exact = "x" in flags or "--exact" in flags
    by_line = ("f" in flags or "--full" in flags) and name in ("pkill", "pgrep")
    if name in ("killall", "pidof") and "r" not in flags:
        return any(word in NAMES for word in words)
    if by_line and not exact:
        return any(matches(word, line, False) for word in words for line in COMMAND_LINES)
    return any(matches(word, process, exact) for word in words for process in NAMES)


def unit_is_desktop(unit):
    stem = UNIT_SUFFIX.sub("", unit).lower()
    if stem == "display-manager" or stem in {name.lower() for name in NAMES} or stem.startswith(UNIT_PREFIXES):
        return True
    return any(stem.startswith(name + sep) for name in DESKTOP_UNITS for sep in ("-", "@", "."))


def unwrapped(name, args):
    """(program, arguments) past setsid and busybox."""
    while name in RUNNERS:
        rest = list(args)
        while rest and rest[0].startswith("-"):
            rest = rest[1:]
        name, args = shell.program(rest)
    return name, args


def plain_words(args, with_value):
    """The arguments that are not options or option values."""
    words, index = [], 0
    while index < len(args):
        word = args[index]
        index += 1
        if word.startswith("-") and len(word) > 1:
            if word in with_value:
                index += 1
        else:
            words.append(word)
    return words


def is_signal_zero(args):
    """`kill -0` and `pkill -0` only test that a process exists."""
    return any(arg in ("-0", "-s0", "--signal=0") for arg in args) or (
        any(arg in ("-s", "--signal") for arg in args) and "0" in args)


def lookup_before(parsed, index):
    """The pgrep or pidof that feeds the command at index through a pipe, skipping filters such as head."""
    for name, args in reversed(parsed[:index]):
        if name in LOOKUPS:
            return name, args
        if name not in FILTERS:
            return None
    return None


def kills_desktop(found, command):
    """Whether one of the commands (guard_lessons.commands) kills or restarts a desktop, session or editor."""
    parsed = [unwrapped(cmd.name, cmd.args) for cmd in found]
    substituted = bool(SUBSTITUTED.search(command))
    for index, (name, args) in enumerate(parsed):
        if name in ("pkill", "killall"):
            hit = not is_signal_zero(args) and aims_at_desktop(name, args)
        elif name == "kill":  # `kill $(pgrep ...)`: the lexer ends kill at its bracket and lists pgrep after it
            hit = substituted and not is_signal_zero(args) and any(
                aims_at_desktop(*later) for later in parsed[index + 1:] if later[0] in LOOKUPS)
        elif name == "xargs":
            plain = plain_words(args, XARGS_VALUES)
            source = lookup_before(parsed, index)
            hit = bool(plain) and plain[0].rpartition("/")[2] == "kill" and source is not None \
                and aims_at_desktop(*source)
        elif name == "systemctl":
            plain = plain_words(args, SYSTEMCTL_VALUES)
            hit = bool(plain) and plain[0] in UNIT_VERBS and any(unit_is_desktop(unit) for unit in plain[1:])
        elif name == "loginctl":
            hit = any(arg in SESSION_VERBS for arg in args)
        else:
            hit = False
        if hit:
            return True
    return False


def problem(command, entry, commands):
    """The refusal text when a command of the line kills or restarts a desktop, session or editor, else None."""
    command = shell.split_heredocs(command)[0]
    if len(command) > MAX_CHARS or not KEYWORDS.search(command):
        return None
    return REASON if kills_desktop(commands(command), command) else None
