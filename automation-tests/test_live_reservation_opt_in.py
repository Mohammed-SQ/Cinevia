import sys,unittest
sys.path.insert(0,"automation-tests")
from live_reservation_opt_in import run
def env():
    return dict(RESERVATION_CONFIRMATION="RESERVE_SANDBOX_APPROVAL_ONCE",
      RUNNER_REPOSITORY="Mohammed-SQ/Cinevia",RUNNER_ACTOR="Mohammed-SQ",
      RUNNER_TRIGGERING_ACTOR="Mohammed-SQ",RUNNER_EVENT="workflow_dispatch",
      RUNNER_REF="refs/heads/automation-controller",
      RUNNER_WORKFLOW_REF="Mohammed-SQ/Cinevia/.github/workflows/live-reservation-opt-in.yml@refs/heads/automation-controller")
class Tests(unittest.TestCase):
    def test_requires_confirmation(self):
        e=env();e["RESERVATION_CONFIRMATION"]=""
        self.assertEqual(run(e),"BLOCKED_RESERVATION_CONFIRMATION")
    def test_wrong_actor(self):
        e=env();e["RUNNER_ACTOR"]="other"
        self.assertEqual(run(e),"BLOCKED_RUNNER_CONTEXT")
    def test_shared_policy_blocks_without_explicit_support(self):
        def forbidden(*args,**kwargs):raise AssertionError("must not write")
        self.assertEqual(run(env(),live_check=forbidden,reserve_fn=forbidden),"BLOCKED_SHARED_APPROVAL_POLICY")
if __name__=="__main__":unittest.main(verbosity=2)
