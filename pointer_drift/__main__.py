import argparse
import json
import sys

from .audit import audit_files
from .report import render


def main(argv=None):
    parser = argparse.ArgumentParser(description='Audit ordinary JSON Pointer bindings using one explicit array identity per watch.')
    parser.add_argument('before')
    parser.add_argument('after')
    parser.add_argument('plan')
    parser.add_argument('--format', choices=('text', 'json'), default='text')
    args = parser.parse_args(argv)
    try:
        report = audit_files(args.before, args.after, args.plan)
    except (ValueError, OSError, RecursionError) as error:
        message = 'unable to read a JSON input' if isinstance(error, OSError) else (
            'JSON exceeds parser nesting' if isinstance(error, RecursionError) else str(error))
        print('error: ' + message, file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps(report, ensure_ascii=True, indent=2) + '\n' if args.format == 'json' else render(report))
    return report['exit_code']


if __name__ == '__main__':
    sys.exit(main())
