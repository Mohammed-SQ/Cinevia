import sys,unittest
sys.path.insert(0,"automation-tests")
from verify_second_sandbox_draft import verify
def good(path,token):
    if "/files" in path:return [{"filename":"automation-tests/self_healing_e2e_fixture_case2.py","status":"added"}]
    return {"number":112,"state":"open","draft":True,"base":{"ref":"automation-sandbox"},
            "head":{"ref":"automation/self-healing-e2e-fixture-20261231","repo":{"full_name":"Mohammed-SQ/Cinevia"}},
            "changed_files":1,"commits":1}
class Tests(unittest.TestCase):
    def test_valid(self):self.assertEqual(verify("mock",good),"SECOND_SANDBOX_DRAFT_VERIFIED_NO_MERGE_NO_WRITE")
    def test_not_draft(self):
        def wrong(p,t):
            r=good(p,t)
            if isinstance(r,dict):r["draft"]=False
            return r
        self.assertEqual(verify("mock",wrong),"BLOCKED_PR_SCOPE")
    def test_extra_file(self):
        def wrong(p,t):
            r=good(p,t)
            if isinstance(r,list):r.append({"filename":"website.js","status":"modified"})
            return r
        self.assertEqual(verify("mock",wrong),"BLOCKED_FILE_SCOPE")
    def test_missing_token(self):self.assertEqual(verify(""),"BLOCKED_MISSING_TOKEN")
if __name__=="__main__":unittest.main(verbosity=2)
