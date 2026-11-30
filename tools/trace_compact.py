# -*- coding: utf-8 -*-
"""A real trace made short for tests/traces/: the game's events and the mod's state changes all kept, the loop (frames,
updates) only around what is worth seeing (see tests/support/compact.py).

Run with Python 2.7 from the repository folder:
    C:\\Python27\\python.exe tools\\trace_compact.py <trace file> <short trace file>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.support import compact  # noqa: E402


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, target = sys.argv[1:]
    with open(source) as f:
        lines = f.read().splitlines()
    short = compact.compact(lines, os.path.basename(source))
    with open(target, 'w') as f:
        f.write('\n'.join(short) + '\n')
    print(short[1])


if __name__ == '__main__':
    main()
