# -*- coding: utf-8 -*-
"""Build the .wotmod package (and optionally install it into the game).

Run with the game's Python version (2.7):
    C:\\Python27\\python.exe build.py            -> build/<id>_<version>.wotmod
    C:\\Python27\\python.exe build.py --install  -> also copy into the game mods folder
Before building it checks that only the WoT API layer imports the game, and runs the tests (tests/).
"""
import ast
import glob
import os
import py_compile
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from xml.sax.saxutils import escape

MOD_ID = 'sagtary.fps_ping'
MOD_NAME = 'FPS, Ping and Lag by Sagtary'
MOD_DESCRIPTION = 'Battle FPS, ping and lag indicator.'
MOD_SCRIPT = 'mod_sagtary_fps_ping'

GAME_DIR = os.environ.get('WOT_DIR', r'D:\programs\World_of_Tanks_EU')
GAME_VERSION = '2.4.2.1'

ROOT = os.path.dirname(os.path.abspath(__file__))
SOURCE_DIR = os.path.join(ROOT, 'src', 'gui', 'mods')
# The entry module the game loads; it holds __version__.
SOURCE = os.path.join(SOURCE_DIR, MOD_SCRIPT + '.py')
BUILD_DIR = os.path.join(ROOT, 'build')
PACKAGE_SCRIPT_DIR = 'res/scripts/client/gui/mods/'

TESTS_DIR = os.path.join(ROOT, 'tests')

# Only the WoT API layer imports the game (see sagtary_fps_ping/__init__.py). The other files import only the mod's
# package (not the API layer) and these modules of the standard library: the core the ones that do not reach out of
# the process (time comes through core/ports.py), the rest (entry module, config, log) also logging, files and time.
PACKAGE = 'gui.mods.sagtary_fps_ping'
API_PACKAGE = PACKAGE + '.wot_api'
API_DIR = 'sagtary_fps_ping/wot_api/'
CORE_DIR = 'sagtary_fps_ping/core/'
CORE_IMPORTS = frozenset(['collections', 'functools', 'itertools', 'math', 're'])
OTHER_IMPORTS = CORE_IMPORTS | frozenset(['logging', 'os', 'time', 'traceback'])
# Files outside the API layer that may import it: the entry module, which hands init() and fini() to it.
API_USERS = frozenset([MOD_SCRIPT + '.py'])

META_XML = """<root>
  <id>{id}</id>
  <version>{version}</version>
  <name>{name}</name>
  <description>{description}</description>
</root>
"""


def read_version():
    with open(SOURCE) as f:
        match = re.search(r"^__version__ = '([^']+)'", f.read(), re.M)
    if not match:
        sys.exit('__version__ not found in ' + SOURCE)
    return match.group(1)


def source_files():
    # Every .py under src/gui/mods as a path relative to it with '/' separators, sorted.
    found = []
    for directory, _, names in os.walk(SOURCE_DIR):
        for name in names:
            if name.endswith('.py'):
                found.append(os.path.relpath(os.path.join(directory, name), SOURCE_DIR).replace(os.sep, '/'))
    return sorted(found)


def imported_modules(path):
    # (line, module name) of every import of a source file, also of the ones inside functions; a relative import's
    # name starts with its dots.
    with open(path) as f:
        tree = ast.parse(f.read(), path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            yield node.lineno, '.' * node.level + (node.module or '')


def import_allowed(relative, module):
    if module == API_PACKAGE or module.startswith(API_PACKAGE + '.'):
        return relative in API_USERS
    if module == PACKAGE or module.startswith(PACKAGE + '.'):
        return True
    return module.split('.')[0] in (CORE_IMPORTS if relative.startswith(CORE_DIR) else OTHER_IMPORTS)


def check_layers():
    # Only the API layer imports the game.
    found = ['%s:%d: imports %s' % (relative, number, module)
             for relative in source_files() if not relative.startswith(API_DIR)
             for number, module in imported_modules(os.path.join(SOURCE_DIR, relative))
             if not import_allowed(relative, module)]
    if found:
        sys.exit('\n'.join(found + ['Only %s imports the game: see sagtary_fps_ping/__init__.py.' % API_DIR]))


def run_tests():
    suite = unittest.TestLoader().discover(TESTS_DIR, top_level_dir=ROOT)
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        sys.exit('tests failed: nothing built')


def compile_scripts(tmp_dir):
    # {relative .pyc path: bytecode}.
    compiled = {}
    for relative in source_files():
        pyc = os.path.join(tmp_dir, relative.replace('/', '_') + 'c')
        # dfile keeps the local source path out of tracebacks in game.log.
        py_compile.compile(os.path.join(SOURCE_DIR, relative), cfile=pyc, dfile='gui/mods/' + relative, doraise=True)
        with open(pyc, 'rb') as f:
            compiled[relative + 'c'] = f.read()
    return compiled


def write_package(path, version, compiled):
    meta = META_XML.format(id=MOD_ID, version=version, name=escape(MOD_NAME), description=escape(MOD_DESCRIPTION))
    # The game expects an uncompressed zip with explicit directory entries.
    directories = set()
    for relative in compiled:
        parts = (PACKAGE_SCRIPT_DIR + relative).split('/')[:-1]
        directories.update('/'.join(parts[:i]) + '/' for i in range(1, len(parts) + 1))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_STORED) as z:
        z.writestr('meta.xml', meta)
        for directory in sorted(directories):
            z.writestr(directory, '')
        for relative in sorted(compiled):
            z.writestr(PACKAGE_SCRIPT_DIR + relative, compiled[relative])


def install(package):
    mods_dir = os.path.join(GAME_DIR, 'mods', GAME_VERSION)
    if not os.path.isdir(mods_dir):
        sys.exit('mods folder not found: ' + mods_dir)
    for old in glob.glob(os.path.join(mods_dir, MOD_ID + '_*.wotmod')):
        print('remove  ' + old)
        os.remove(old)
    shutil.copy2(package, mods_dir)
    print('install ' + os.path.join(mods_dir, os.path.basename(package)))


def main():
    if sys.version_info[:2] != (2, 7):
        sys.exit('Run with Python 2.7 (the game bytecode version), got ' + sys.version.split()[0])

    check_layers()
    run_tests()
    version = read_version()
    tmp_dir = tempfile.mkdtemp()
    try:
        compiled = compile_scripts(tmp_dir)
    finally:
        shutil.rmtree(tmp_dir)

    if not os.path.isdir(BUILD_DIR):
        os.makedirs(BUILD_DIR)
    package = os.path.join(BUILD_DIR, '%s_%s.wotmod' % (MOD_ID, version))
    write_package(package, version, compiled)
    print('build   ' + package)

    if '--install' in sys.argv[1:]:
        install(package)


if __name__ == '__main__':
    main()
