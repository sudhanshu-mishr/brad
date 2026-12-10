import unittest
from unittest.mock import patch
import sara_voice

class SaraVoiceTests(unittest.TestCase):
    def test_reject_short_pcm(self):
        with self.assertRaises(ValueError):
            sara_voice.transcribe_pcm(b"\0\0")
    def test_cancel_by_default(self):
        with patch("builtins.input", return_value=""):
            self.assertEqual(sara_voice.review_transcript("Google kholo"), "")
    def test_accept_transcript(self):
        with patch("builtins.input", return_value="y"):
            self.assertEqual(sara_voice.review_transcript("Google kholo"), "Google kholo")
    def test_edit_transcript(self):
        with patch("builtins.input", side_effect=["e", "YouTube kholo"]):
            self.assertEqual(sara_voice.review_transcript("Google kholo"), "YouTube kholo")

if __name__ == "__main__":
    unittest.main()
