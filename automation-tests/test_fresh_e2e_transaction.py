import sys,unittest
sys.path.insert(0,"automation-tests")
from fresh_e2e_transaction import Target,execute
T=Target(123,1,"a"*40)
class Harness:
    def __init__(self):self.calls=[];self.override={}
    def fn(self,name,default):
        def call(t):
            self.calls.append(name)
            value=self.override.get(name,default)
            if isinstance(value,Exception):raise value
            return value
        return call
    def run(self):
        return execute(T,attest=self.fn("attest",True),
          approve=self.fn("approve",True),patch_check=self.fn("patch",True),
          duplicate_check=self.fn("duplicate","NONE"),
          reserve_once=self.fn("reserve","RESERVATION_CREATED_NO_WRITE_AUTHORIZATION"),
          draft_once=self.fn("draft","SANDBOX_DRAFT_CREATED_REQUIRES_HUMAN_REVIEW"))
class Tests(unittest.TestCase):
    def test_full_transaction_contract(self):
        h=Harness()
        self.assertEqual(h.run(),"NEW_SANDBOX_DRAFT_CREATED_NO_MERGE_NO_DEPLOY")
        self.assertEqual(h.calls,["attest","approve","patch","duplicate","reserve","draft"])
    def test_untrusted_failure_blocks_before_writes(self):
        h=Harness();h.override["attest"]=False
        self.assertEqual(h.run(),"BLOCKED_ATTESTATION")
        self.assertNotIn("reserve",h.calls)
    def test_missing_approval_blocks_before_writes(self):
        h=Harness();h.override["approve"]=False
        self.assertEqual(h.run(),"BLOCKED_APPROVAL")
        self.assertNotIn("reserve",h.calls)
    def test_wrong_patch_blocks_before_writes(self):
        h=Harness();h.override["patch"]=False
        self.assertEqual(h.run(),"BLOCKED_PATCH_SCOPE")
        self.assertNotIn("reserve",h.calls)
    def test_existing_draft_reuses_without_writes(self):
        h=Harness();h.override["duplicate"]="EXISTING_VERIFIED"
        self.assertEqual(h.run(),"EXISTING_DRAFT_REUSED_NO_WRITE")
        self.assertNotIn("reserve",h.calls)
    def test_race_or_reservation_failure_never_writes_draft(self):
        h=Harness();h.override["reserve"]="BLOCKED_ALREADY_RESERVED_OR_INVALID"
        self.assertEqual(h.run(),"BLOCKED_RESERVATION")
        self.assertNotIn("draft",h.calls)
    def test_partial_draft_failure_never_retries(self):
        h=Harness();h.override["draft"]=RuntimeError("network lost")
        self.assertEqual(h.run(),"BLOCKED_DRAFT_UNCERTAIN_MANUAL_REVIEW")
        self.assertEqual(h.calls.count("draft"),1)
    def test_invalid_target_does_not_call_dependencies(self):
        self.assertEqual(execute(Target(123,1,"bad"),attest=None,approve=None,
            patch_check=None,duplicate_check=None,reserve_once=None,draft_once=None),
            "BLOCKED_TARGET")
if __name__=="__main__":unittest.main(verbosity=2)
