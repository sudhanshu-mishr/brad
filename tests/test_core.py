import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import brad
class CoreTests(unittest.TestCase):
    def test_scope(self):
        with tempfile.TemporaryDirectory() as d, patch.object(brad,'ROOT',Path(d)):
            self.assertEqual(brad.scoped('hello.txt'),Path(d)/'hello.txt')
            with self.assertRaises(ValueError): brad.scoped('../outside')
    def test_bad_action(self):
        with self.assertRaises(ValueError): brad.execute({'kind':'shell','command':'ls'})
    def test_bad_url(self):
        with self.assertRaises(ValueError): brad.execute({'kind':'open_url','url':'file:///etc/passwd'},allow_web=True)
if __name__=='__main__': unittest.main()
