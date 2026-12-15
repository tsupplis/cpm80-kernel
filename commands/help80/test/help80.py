"""Look up each distributed command in the native, indexed help database."""

from pathlib import Path
import subprocess
import sys


def main(commands):
    folder = Path(__file__).resolve().parents[3] / 'commands/help80'
    def page(*topic):
        return subprocess.run(['tnylpo', '-n', 'help80.com', *topic, '[nopage]'],
                              cwd=folder, input='\n', capture_output=True, text=True,
                              timeout=10, check=True).stdout

    for command in commands:
        output = page(command)
        # A failed lookup also lists topics. Match the first heading of the
        # displayed page, so an index entry or a prefix match cannot pass.
        lines = output.strip().splitlines()
        if not lines or lines[0].strip() != command.upper() or 'HELP80>' not in lines[-1]:
            raise SystemExit(f'HELP80 {command.upper()} failed to display its page')
        if command.lower() == 'pip':
            if 'Put [Gn] on the source' not in output or 'Read the source from user n' not in page('pip', 'options'):
                raise SystemExit('HELP80 PIP must describe G as a source option')
            examples = page('pip', 'examples')
            if 'PIP newdraft.txt=oldraft.txt[G0]' not in examples:
                raise SystemExit('HELP80 PIP missing the source-user example')
            for line in examples.splitlines():
                if '>PIP ' in line.upper() and '[G' in line.upper().split('=', 1)[0]:
                    raise SystemExit(f'HELP80 PIP puts G on the destination: {line}')
    print(f'HELP80 displayed all {len(commands)} command topics.')


if __name__ == '__main__':
    main(sys.argv[1:])
