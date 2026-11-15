"""Small local release inventory, link and pattern check; not a security guarantee."""
import ast
from pathlib import Path
import re
import sys

EXPECTED = frozenset('''
.gitignore .github/workflows/ci.yml AGENTS.md README.md LICENSE THIRD_PARTY_NOTICES.md
docs/architecture.md docs/related-work.md
examples/before.json examples/after-swap.json examples/after-ambiguous.json examples/watches.json
pointer_drift/__init__.py pointer_drift/__main__.py pointer_drift/audit.py
pointer_drift/loading.py pointer_drift/pointers.py pointer_drift/report.py
scripts/check_release.py tests/test_audit.py tests/test_loading_cli.py
tests/test_pointers.py tests/test_release.py
'''.split())
ALLOWED = {'argparse', 'decimal', 'json', 'os', 'pathlib', 're', 'stat', 'sys'}
PATTERNS = (
    r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
    r'\bgh[pousr]_[A-Za-z0-9]{20,}\b', r'\bgithub_pat_[A-Za-z0-9_]{30,}\b',
    r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b', r'\bxox[baprs]-[A-Za-z0-9-]{20,}\b',
    r'/(?:Users|home)/[^/\s]+/',
)


def check(root):
    root = Path(root).resolve(); found = set(); pending = [root]
    while pending:
        directory = pending.pop()
        for path in directory.iterdir():
            if path.name == '__pycache__' or (directory == root and path.name in {'.git', 'out', '.DS_Store'}):
                continue
            if path.is_symlink():
                raise ValueError('symlink in release inventory')
            if path.is_dir(): pending.append(path)
            elif path.is_file(): found.add(path.relative_to(root).as_posix())
            else: raise ValueError('nonregular release entry')
    if found != EXPECTED:
        raise ValueError('release inventory mismatch')
    links = 0
    for name in sorted(found):
        text = (root / name).read_text(encoding='utf-8')
        if '\0' in text or any(re.search(pattern, text) for pattern in PATTERNS):
            raise ValueError('binary or credential/private-path pattern in ' + name)
        if name.endswith('.md'):
            for target in re.findall(r'\[[^\]]+\]\(([^)\s]+)\)', text):
                if target.startswith(('https://', 'http://', '#')): continue
                destination = ((root / name).parent / target.split('#')[0]).resolve()
                if not destination.is_relative_to(root) or destination.relative_to(root).as_posix() not in EXPECTED:
                    raise ValueError('missing or out-of-scope local link')
                links += 1
        if name.endswith('.py'):
            tree = ast.parse(text, filename=name)
            if name.startswith('pointer_drift/'):
                for node in ast.walk(tree):
                    names = []
                    if isinstance(node, ast.Import): names = [item.name.split('.')[0] for item in node.names]
                    elif isinstance(node, ast.ImportFrom) and not node.level: names = [(node.module or '').split('.')[0]]
                    if any(module not in ALLOWED for module in names):
                        raise ValueError('runtime import needs review')
    if not (root / 'LICENSE').read_text().startswith('MIT License\n'):
        raise ValueError('missing MIT license')
    return {'files': len(found), 'local_links': links}


if __name__ == '__main__':
    try:
        result = check(Path(__file__).resolve().parents[1])
        print(f"PASS: {result['files']} files; {result['local_links']} local links; patterns and imports checked")
    except (OSError, ValueError, SyntaxError) as error:
        print(str(error), file=sys.stderr); sys.exit(1)
