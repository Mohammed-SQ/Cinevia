import importlib.util
import unittest
spec = importlib.util.spec_from_file_location("gate", "automation-tests/ci_failure_draft_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
def run(**kw):
    r = dict(repository={"full_name":"Mohammed-SQ/Cinevia"},head_branch="automation-sandbox",status="completed",conclusion="failure",name=gate.ALLOWED_WORKFLOW,event="workflow_dispatch")
    r.update(kw)
    return r
class Tests(unittest.TestCase):
    def test_allowlisted_sandbox_requires_review(self):
        self.assertEqual(gate.inspect(run(),[{"name":gate.ALLOWED_JOB,"conclusion":"failure"}]),"SANDBOX_REVIEW_REQUIRED")
    def test_reject_untrusted(self):
        for key,value in [("head_branch","samsung-remote-fix"),("conclusion","success"),("status","in_progress"),("event","pull_request"),("name","CINEVIA Web player"),("repository",{"full_name":"other/repo"})]:
            self.assertEqual(gate.inspect(run(**{key:value}),[{"name":gate.ALLOWED_JOB,"conclusion":"failure"}]),"MANUAL_REVIEW")
    def test_reject_unknown_or_multiple_jobs(self):
        self.assertEqual(gate.inspect(run(),[{"name":"Build","conclusion":"failure"}]),"MANUAL_REVIEW")
        self.assertEqual(gate.inspect(run(),[]),"MANUAL_REVIEW")
if __name__=="__main__":
    unittest.main(verbosity=2)
