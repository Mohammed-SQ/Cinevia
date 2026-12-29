import sys
import unittest
sys.path.insert(0, "automation-tests")
from fixture_attempt_log_reader import validate_download_url
class AzureRedirectTests(unittest.TestCase):
    def test_exact_observed_host(self):
        url = "https://productionresultssa3.blob.core.windows.net/path?sig=example"
        self.assertEqual(validate_download_url(url), url)
    def test_reject_lookalikes(self):
        for url in ("https://productionresultssa3.blob.core.windows.net.evil.org/path",
                    "http://productionresultssa3.blob.core.windows.net/path",
                    "https://productionresultssa4.blob.core.windows.net/path",
                    "https://user@productionresultssa3.blob.core.windows.net/path",
                    "https://productionresultssa3.blob.core.windows.net:444/path"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    validate_download_url(url)
if __name__ == "__main__":
    unittest.main(verbosity=2)
