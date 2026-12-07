"""Generate embedded game settings from a chosen Celio config directory.

The output uses the same header format as make_game_settings.py.
"""

import argparse
from pathlib import Path

import make_game_settings


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--configs", required=True, type=Path)
    parser.add_argument("--target", required=True, type=Path)
    args = parser.parse_args()

    configs = args.configs.resolve()
    if not configs.is_dir():
        parser.error(f"Config directory does not exist: {configs}")
    if not list(configs.glob("*.json")):
        parser.error(f"No JSON game configs found in: {configs}")

    make_game_settings.CONFIGS = configs
    make_game_settings.generate(args.target)


if __name__ == "__main__":
    main()
