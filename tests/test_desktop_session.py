import unittest
from desktop_session import DesktopSession
from local_runtime import check_action
from sara_voice import signal_rms
from array import array

class SessionTests(unittest.TestCase):
    def test_action_validation(self):
        for action in ({"kind":"shell"},{"kind":"remember","text":42},{"kind":"open_app","name":"unknown"},{"kind":"read_file","path":"x","extra":"y"}):
            with self.assertRaises(ValueError): check_action(action)
    def test_approval_is_exact_and_one_time(self):
        s=DesktopSession()
        s.accept("open calculator",{"reply":"Opening","actions":[{"kind":"open_app","name":"calculator"}]})
        action=s.next_action()
        with self.assertRaises(ValueError): s.approve({"kind":"open_app","name":"editor"})
        self.assertEqual(s.approve(action),action)
        with self.assertRaises(ValueError): s.approve(action)
    def test_web_default_and_revocation(self):
        s=DesktopSession()
        p={"reply":"Search","actions":[{"kind":"search","query":"VLSI"}]}
        self.assertEqual(len(s.accept("search",p)),1)
        self.assertIsNone(s.next_action())
        s.set_web(True)
        self.assertEqual(s.accept("search",p),[])
        action=s.next_action()
        s.set_web(False)
        with self.assertRaises(ValueError): s.approve(action)
    def test_context_is_bounded_and_clearable(self):
        s=DesktopSession()
        for i in range(10): s.accept(str(i),{"reply":"hi","actions":[]})
        self.assertEqual(len(s.context()),8)
        s.clear()
        self.assertEqual(s.context(),[])
    def test_signal_rms(self):
        self.assertEqual(signal_rms(array("h",[100]*1600).tobytes()),0)
        self.assertAlmostEqual(signal_rms(array("h",[-500,500]*800).tobytes()),500)

if __name__=="__main__": unittest.main()
