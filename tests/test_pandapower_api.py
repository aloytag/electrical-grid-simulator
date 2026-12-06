"""Regression test: every pandapower API point used by EGS must exist.

pandapower removes or moves functions between releases (e.g. the drop_*
family moved from the pandapower top level to pandapower.toolbox in
pandapower 3.x). This audit walks the EGS source (excluding the vendored
NodeGraphQt6/qdarktheme2 forks) and asserts that:

- every `pp.X` attribute and every `pp.create.X` function referenced by
  the code exists in the installed pandapower, and
- every name imported from any `pandapower[.submodule]` module
  (e.g. `from pandapower.toolbox import drop_buses`) exists in that module.

Run with the development venv:

    /home/usuario/.venv-main/bin/python tests/test_pandapower_api.py
"""

import ast
import glob
import importlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')

VENDORED = ('NodeGraphQt6', 'qdarktheme2')

PP_CALL = re.compile(r'\bpp\.([a-zA-Z_][a-zA-Z0-9_]*)')
PP_CREATE_CALL = re.compile(r'\bpp\.create\.([a-zA-Z_][a-zA-Z0-9_]*)')


def egs_source_files():
    for path in glob.glob(os.path.join(SRC, '**', '*.py'), recursive=True):
        rel = os.path.relpath(path, SRC)
        if rel.startswith(VENDORED):
            continue
        yield path


def pandapower_imports(source, tree):
    """Yield (module_name, [names]) for every `from pandapower... import ...`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and \
                (node.module == 'pandapower' or node.module.startswith('pandapower.')):
            yield node.module, [alias.name for alias in node.names]


def test_pandapower_api_used_by_egs_exists():
    import pandapower as pp
    import pandapower.create as ppc

    pp_names, create_names = set(), set()
    imported_from_submodule = []  # (module, name, file)
    for path in egs_source_files():
        with open(path, encoding='utf-8') as f:
            source = f.read()
        tree = ast.parse(source, filename=path)
        for module, names in pandapower_imports(source, tree):
            for name in names:
                if name != '*':
                    imported_from_submodule.append((module, name, path))
        # Ignore submodule paths like `pp.create.create_bus`: keep the
        # create.* names for the ppc audit, other names for the pp audit.
        for match in PP_CREATE_CALL.findall(source):
            create_names.add(match)
        cleaned = PP_CREATE_CALL.sub('', source)
        for match in PP_CALL.findall(cleaned):
            pp_names.add(match)

    missing_pp = sorted(n for n in pp_names if not hasattr(pp, n))
    missing_create = sorted(n for n in create_names if not hasattr(ppc, n))
    assert not missing_pp, (
        'attributes missing from the installed pandapower '
        f'{pp.__version__}: {missing_pp}')
    assert not missing_create, (
        'functions missing from pandapower.create: ' + str(missing_create))

    missing_imports = []
    for module, name, path in imported_from_submodule:
        try:
            target = importlib.import_module(module)
        except ImportError as exc:
            missing_imports.append(f'{module}: {exc}')
            continue
        if not hasattr(target, name):
            missing_imports.append(f'from {module} import {name}  ({path})')
    assert not missing_imports, (
        'names missing from pandapower submodules:\n' + '\n'.join(missing_imports))


if __name__ == '__main__':
    test_pandapower_api_used_by_egs_exists()
    print('OK')
