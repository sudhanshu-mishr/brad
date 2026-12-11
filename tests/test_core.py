import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import brad
class CoreTests(unittest.TestCase):
    def test_scope(self):
        with tempfile.TemporaryDirectory() as d, patch.object(brad,'ROOT',Path(d).resolve()):
            self.assertEqual(brad.scoped('hello.txt'),Path(d).resolve()/'hello.txt')
            with self.assertRaises(ValueError): brad.scoped('../outside')
    def test_portable_paths_and_root_alias(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"folder").mkdir()
            (root/"folder"/"test.txt").write_text("hello")
            with patch.object(brad,"ROOT",root/"folder"/".."):
                self.assertEqual(brad.scoped("folder/test.txt"),root/"folder"/"test.txt")
                self.assertEqual(brad.scoped("folder\\test.txt"),root/"folder"/"test.txt")
                self.assertEqual(brad.execute({"kind":"find_files","query":"test.txt"}),"folder/test.txt")
                self.assertEqual(brad.execute({"kind":"list_files","path":"."}),"folder")
                for path in ("../outside","folder/../outside",".hidden","C:\\Windows\\system.ini","file.txt:stream","NUL.txt","folder/trailing."):
                    with self.subTest(path=path),self.assertRaises(ValueError):brad.scoped(path)
    def test_bad_action(self):
        with self.assertRaises(ValueError): brad.execute({'kind':'shell','command':'ls'})
    def test_bad_url(self):
        with self.assertRaises(ValueError): brad.execute({'kind':'open_url','url':'file:///etc/passwd'},allow_web=True)
if __name__=='__main__': unittest.main()
