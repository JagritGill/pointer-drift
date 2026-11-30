from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from pointer_drift.loading import load_json, same_value, validate_tree

CMD=[sys.executable,'-B','-m','pointer_drift']


class LoadingCliTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'input.json'

    def load(self,data):
        self.path.write_bytes(data);return load_json(self.path)

    def cli(self,*args):
        return subprocess.run(CMD+list(args),capture_output=True,text=True,timeout=10)

    def test_exact_numeric_equality_and_boolean_separation(self):
        values=self.load(b'[9007199254740993,9007199254740992,1,1.0,0.10000000000000000001,0.1,true]')
        self.assertFalse(same_value(values[0],values[1]));self.assertTrue(same_value(values[2],values[3]))
        self.assertFalse(same_value(values[4],values[5]));self.assertFalse(same_value(values[2],values[6]))
        self.assertTrue(same_value({'a':1,'b':[None]},{'b':[None],'a':Decimal('1')}))

    def test_invalid_json_duplicates_bom_unicode_and_number_bounds(self):
        for data in (b'{"a":1,"a":2}',b'NaN',b'Infinity',b'\xff',b'\xef\xbb\xbf{}',b'"\\ud800"',
                     b'{} garbage',b'{"secret":',b'1'*129,b'1e'+b'9'*50):
            with self.subTest(data=data),self.assertRaises(ValueError):self.load(data)
        self.assertEqual(self.load(b'"\\ud83d\\ude80"'),'🚀')
        self.assertEqual(self.load(b'"\\u0000"'),'\0')

    def test_literal_exponent_bounds_before_decimal_conversion(self):
        self.assertEqual(self.load(b'1E+999999999999999999'), Decimal('1E+999999999999999999'))
        self.assertEqual(self.load(b'1e-999999999999999999'), Decimal('1e-999999999999999999'))
        for data in (b'1E+1000000000000000000', b'1e-1000000000000000000',
                     b'0e1000000000000000000', b'0e-1000000000000000000'):
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, 'JSON exponent'):
                self.load(data)

    def test_resource_limits_and_regular_files(self):
        with patch('pointer_drift.loading.MAX_BYTES',2):
            self.assertEqual(self.load(b'{}'),{})
            with self.assertRaises(ValueError):self.load(b'{} ')
        with patch('pointer_drift.loading.MAX_NODES',3):
            validate_tree({'a':None})
            with self.assertRaises(ValueError):validate_tree([1,2,3])
        with patch('pointer_drift.loading.MAX_DEPTH',2):
            validate_tree([[None]])
            with self.assertRaises(ValueError):validate_tree([[[None]]])
        with self.assertRaises(ValueError):self.load(json.dumps('x'*16385).encode())
        with self.assertRaises(ValueError):load_json(Path(self.temp.name))
        with self.assertRaises(ValueError):load_json(Path(self.temp.name)/'absent')

    def test_real_examples_statuses_and_no_raw_snapshot_values(self):
        for after,expected in (('after-swap',1),('after-ambiguous',2),('before',0)):
            for fmt in ('text','json'):
                p=self.cli('examples/before.json',f'examples/{after}.json','examples/watches.json','--format',fmt)
                self.assertEqual(p.returncode,expected,p.stderr);self.assertEqual(p.stderr,'')
                self.assertNotIn('alpha',p.stdout);self.assertNotIn('beta',p.stdout);self.assertNotIn('ready',p.stdout)
                if fmt=='json':self.assertEqual(json.loads(p.stdout)['exit_code'],expected)

    def test_malformed_input_is_fatal_without_partial_report(self):
        self.path.write_text('{"PRIVATE_SYNTHETIC_VALUE":')
        p=self.cli(str(self.path),'examples/before.json','examples/watches.json')
        self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,'')
        self.assertNotIn('PRIVATE_SYNTHETIC_VALUE',p.stderr);self.assertNotIn(str(self.path),p.stderr)
        p=self.cli('missing.json','examples/before.json','examples/watches.json')
        self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,'')

    def test_help_and_usage(self):
        self.assertEqual(self.cli('--help').returncode,0)
        p=self.cli();self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,'')
