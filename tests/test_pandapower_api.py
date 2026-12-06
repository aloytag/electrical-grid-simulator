"""Regression test: every pandapower API point used by EGS must exist.

pandapower removes or moves functions between releases (e.g. the drop_*
family moved from the pandapower top level to pandapower.toolbox in
pandapower 3.x). This audit walks the EGS source (excluding the vendored
NodeGraphQt6/qdarktheme2 forks) and asserts that every `pp.X` attribute and
every `pp.create.X` function referenced by the code exists in the installed
pandapower.

Run with the development venv:

    /home/usuario/.venv-main/bin/python tests/test_pandapower_api.py
"""

import glob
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


def test_pandapower_api_used_by_egs_exists():
    import pandapower as pp
    import pandapower.create as ppc

    pp_names, create_names = set(), set()
    for path in egs_source_files():
        with open(path, encoding='utf-8') as f:
            source = f.read()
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


if __name__ == '__main__':
    test_pandapower_api_used_by_egs_exists()
    print('OK')
