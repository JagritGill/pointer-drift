import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('release','scripts/check_release.py')
release=importlib.util.module_from_spec(spec);spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def test_exact_readme_example(self):
        text=Path('README.md').read_text()
        expected=re.search(r'<!-- example-output:start -->\n```text\n(.*?)```\n<!-- example-output:end -->',text,re.S).group(1)
        p=subprocess.run([sys.executable,'-B','-m','pointer_drift','examples/before.json','examples/after-swap.json','examples/watches.json'],capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,1,p.stderr);self.assertEqual(p.stdout,expected)

    def test_inventory_and_local_links(self):
        r=release.check(Path.cwd());self.assertEqual(r['files'],23);self.assertGreaterEqual(r['local_links'],20)

    def test_rejects_unintended_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in release.EXPECTED:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(name,p)
            extra=root/'unintended.json';extra.write_text('{}')
            with self.assertRaisesRegex(ValueError,'inventory'):release.check(root)
            extra.unlink()
            readme=(root/'README.md').read_bytes()
            for data in (b'\xff',b'\0',readme+b'\n[escape](../external.md)',readme+('\ngh'+'p_'+'Z'*32).encode()):
                (root/'README.md').write_bytes(data)
                with self.assertRaises(ValueError):release.check(root)
            (root/'README.md').write_bytes(readme)
            source=root/'pointer_drift/audit.py';original=source.read_text();source.write_text(original+'\nimport socket\n')
            with self.assertRaisesRegex(ValueError,'import'):release.check(root)
            source.write_text(original)
            (root/'LICENSE').unlink();(root/'LICENSE').symlink_to('README.md')
            with self.assertRaisesRegex(ValueError,'symlink'):release.check(root)
