import sys
import unittest
sys.path.insert(0, "automation-tests")
from fixture_attempt_log_reader import validate_download_url

class SignedLogHostTests(unittest.TestCase):
    def test_observed_host_31(self):
        url = "https://productionresultssa31.blob.core.windows.net/path?sig=example"
        self.assertEqual(validate_download_url(url), url)
    def test_other_storage_hosts_refused(self):
        for url in (
            "https://productionresultssa32.blob.core.windows.net/path",
            "https://productionresultssa31.blob.core.windows.net.evil.com/path",
            "http://productionresultssa31.blob.core.windows.net/path",
            "https://user@productionresultssa31.blob.core.windows.net/path",
            "https://productionresultssa31.blob.core.windows.net:444/path",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_download_url(url)

if __name__ == "__main__":
    unittest.main(verbosity=2)
