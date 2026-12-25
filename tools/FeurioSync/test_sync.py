import unittest, tempfile, sys
from pathlib import Path
from unittest.mock import patch
import sync as s

def disc(code,title):
    return b'#'+code+b'\r\nA:Rock Band\r\nT:'+title+b'\r\nX:Note /  a\r\nR:1\r\n0:16,44100,0,song / test [radio edit]\r\n$\r\n'

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        s.ROOT=Path(t.name)
        self.src=s.ROOT/'desktop.cdb'
        self.dst=s.ROOT/'server'/'db_personal.cdb'
        self.dst.parent.mkdir()
        self.old=b'!0\r\n<LIST>\r\n'+disc(b'12345678',b'unchanged')
        self.new=self.old+disc(b'12345678',b'album - title')
        self.dst.write_bytes(self.old)
        self.src.write_bytes(self.new)

    def run_sync(self,local=True):
        return s.sync(self.src,self.dst,local,s.sha(self.src.read_bytes()))

    def test_wait(self):
        with patch.object(s,'closed',return_value=False):
            self.assertTrue(self.run_sync())
        self.assertEqual(self.src.read_bytes(),self.new)
        fixed=self.dst.read_bytes()
        self.assertTrue(fixed.startswith(self.old))
        self.assertIn(b'Album-Title',fixed)
        self.assertIn(b'Song-Test (Radio Edit)',fixed)
        self.assertEqual(fixed.count(b'X:Note /  a'),2)
        with patch.object(s,'closed',return_value=True):
            self.assertFalse(self.run_sync())
        self.assertEqual(self.src.read_bytes(),fixed)
        self.assertEqual(next((s.ROOT/'FeurioSync-Backup').glob('*.bak')).read_bytes(),self.new)
        self.assertEqual(next((self.dst.parent/'FeurioSync-Backup').glob('*.bak')).read_bytes(),self.old)

    def test_bad(self):
        for raw in (self.new[:-6],self.new.replace(b'R:1',b'R:2'),self.new.replace(b'12345678',b'99999999')):
            self.src.write_bytes(raw)
            with self.assertRaises(ValueError): self.run_sync()
            self.assertEqual(self.dst.read_bytes(),self.old)

    def test_separate(self):
        self.run_sync(False)
        self.dst.write_bytes(self.old)
        with self.assertRaises(ValueError): self.run_sync(False)

    def test_rotate(self):
        for i in range(7):
            self.src.write_bytes(self.new.replace(b'album',b'album'+str(i).encode()))
            self.run_sync(False)
        self.assertEqual(len(list((self.dst.parent/'FeurioSync-Backup').glob('*.bak'))),5)

    def test_real(self):
        if len(sys.argv)<2: self.skipTest('optional CDB')
        raw=Path(sys.argv[1]).read_bytes()
        out,changes,n=s.prepare(raw+disc(b'FEEDFACE',b'ac/dc live'),raw)
        self.assertTrue(out.startswith(raw))
        self.assertTrue(out.endswith(b'Song-Test (Radio Edit)\r\n$\r\n'))
        self.assertIn(b'T:AC-DC (Live)',out[len(raw):])
        print(n,'CDs,',changes,'corrections')

if __name__=='__main__':
    unittest.main(argv=sys.argv[:1])
