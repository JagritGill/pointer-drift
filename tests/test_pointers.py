import unittest

from pointer_drift.pointers import encode, resolve, tokens


class PointerTests(unittest.TestCase):
    def test_exact_escaping_empty_keys_and_unicode(self):
        data={'a/b':{'~1':{'':42}},'01':'object-key','é':1,'e\u0301':2}
        self.assertEqual(resolve(data,tokens('/a~1b/~01/')), (42,None))
        self.assertEqual(resolve(data,tokens('/01')),('object-key',None))
        self.assertEqual(resolve(data,tokens('/é')),(1,None))
        self.assertEqual(resolve(data,tokens('/e\u0301')),(2,None))
        self.assertEqual(tokens(encode(('a/b','~1','','\n'))),('a/b','~1','','\n'))
        self.assertEqual(resolve(data,tokens('')),(data,None))

    def test_invalid_syntax_and_bounds(self):
        for pointer in ('#','/a~','/a~2','relative',None,'/'*65,'/'+'x'*1024):
            with self.subTest(pointer=pointer),self.assertRaises(ValueError): tokens(pointer)
        self.assertEqual(tokens('/~01'),('~1',))

    def test_array_tokens_are_not_object_tokens(self):
        for token in ('00','01','-','-1','+1','١','1.0','3','9'*1000):
            self.assertEqual(resolve([0,1,2],(token,))[1],'unresolved_index')
        self.assertEqual(resolve([None,4],('0',)),(None,None))
        self.assertEqual(resolve([None,4],('1',)),(4,None))
        self.assertEqual(resolve({'-':9},('-',)),(9,None))

    def test_object_only_resolution_and_terminal_array(self):
        self.assertEqual(resolve({'a':[3]},('a',),arrays=False),([3],None))
        self.assertEqual(resolve({'a':[3]},('a','0'),arrays=False)[1],'untracked_array')
        self.assertEqual(resolve({'a':None},('a','x'))[1],'not_container')
        self.assertEqual(resolve({},('missing',))[1],'missing_member')
