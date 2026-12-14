"""Test helpers for the interchangeable sensor modules, which are switched off for now
(MODULE_PORT_ENABLED = False in the main program: no S or 2 view, no module port).

menu_letters(src)   the main menu letters as the program builds them from its source text.
with_modules(path)  a temporary copy of the program folder with the modules switched back on. The module tests
                    and the smoke tests that use a module alert run against it, so the kept module code stays
                    tested for when the modules come back."""
import os
import shutil
import tempfile

OFF = "MODULE_PORT_ENABLED = False"
ON = "MODULE_PORT_ENABLED = True"


def menu_letters(src):
    block = src.split("menu_items = [")[1].split("]")[0]
    letters = [l.strip()[2] for l in block.splitlines() if l.strip().startswith('("')]
    if OFF in src:
        return [x for x in letters if x not in ("S", "2")]
    if "MODULE_PORT2_ENABLED = False" in src:
        return [x for x in letters if x != "2"]
    return letters


def with_modules(path):
    here = os.path.dirname(os.path.abspath(path))
    copy = tempfile.mkdtemp(prefix="urbex_modules_on_")
    for name in os.listdir(here):
        if name.endswith(".py"):
            shutil.copy(os.path.join(here, name), copy)
    target = os.path.join(copy, os.path.basename(path))
    with open(target) as f:
        src = f.read()
    if OFF in src:
        with open(target, "w") as f:
            f.write(src.replace(OFF, ON, 1))
    return target
