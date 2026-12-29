import sys
import unittest
sys.path.insert(0,"automation-tests")
from fixture_attempt_log_reader import validate_download_url
class RedirectTests(unittest.TestCase):
    def test_allowed_signed_log_host(self):
        self.assertEqual(validate_download_url("https://results-receiver.actions.githubusercontent.com/path?sig=x"),
                         "https://results-receiver.actions.githubusercontent.com/path?sig=x")
    def test_reject_untrusted_destinations(self):
        for url in ("http://results-receiver.actions.githubusercontent.com/log",
                    "https://results-receiver.actions.githubusercontent.com.evil.com/log",
                    "https://evil.com/log","https://user:pass@objects.githubusercontent.com/log",
                    "https://objects.githubusercontent.com:8443/log"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    validate_download_url(url)
if __name__=="__main__":
    unittest.main(verbosity=2)
