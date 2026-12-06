"""Look up each distributed command in the native, indexed help database."""

from pathlib import Path
import subprocess
import sys


def main(commands):
    folder = Path(__file__).resolve().parents[1] / 'commands/help80'
    for command in commands:
        result = subprocess.run(['tnylpo', '-n', 'help80.com', command, '[nopage]'],
                                cwd=folder, input='\n', capture_output=True, text=True,
                                timeout=10, check=True)
        # A failed lookup also lists topics. Match the first heading of the
        # displayed page, so an index entry or a prefix match cannot pass.
        lines = result.stdout.strip().splitlines()
        if not lines or lines[0].strip() != command.upper() or 'HELP80>' not in lines[-1]:
            raise SystemExit(f'HELP80 {command.upper()} failed to display its page')
    print(f'HELP80 displayed all {len(commands)} command topics.')


if __name__ == '__main__':
    main(sys.argv[1:])
