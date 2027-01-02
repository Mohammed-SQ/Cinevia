import sys,unittest
sys.path.insert(0,"automation-tests")
from sandbox_e2e_draft_writer import write_or_reuse,HEAD,BASE,PATH
OK=("HUMAN_APPROVED_SANDBOX_E2E","ATTESTED_NEW_SANDBOX_FAILURE",
    "RESERVATION_CREATED_NO_WRITE_AUTHORIZATION")
class API:
    def __init__(self,existing=False):self.existing=existing;self.posts=0
    def __call__(self,token,method,path,payload=None):
        if method=="POST":
            self.posts+=1
            return {"draft":True,"base":{"ref":BASE},"head":{"ref":HEAD}}
        if path.startswith("/branches/"):return {"name":path.removeprefix("/branches/")}
        if path.startswith("/compare/"):return {"files":[{"filename":PATH,"status":"added"}]}
        if path.startswith("/pulls?"):
            return ([{"draft":True,"base":{"ref":BASE},"head":{"ref":HEAD}}] if self.existing else [])
        raise AssertionError(path)
class Tests(unittest.TestCase):
    def test_create_draft(self):
        api=API()
        self.assertEqual(write_or_reuse("mock",*OK,api),"SANDBOX_DRAFT_CREATED_REQUIRES_HUMAN_REVIEW")
        self.assertEqual(api.posts,1)
    def test_existing_draft_no_write(self):
        api=API(existing=True)
        self.assertEqual(write_or_reuse("mock",*OK,api),"EXISTING_SANDBOX_DRAFT_REUSED_NO_WRITE")
        self.assertEqual(api.posts,0)
    def test_missing_approval(self):
        api=API()
        self.assertEqual(write_or_reuse("mock","NO",*OK[1:],api),"BLOCKED_APPROVAL")
        self.assertEqual(api.posts,0)
    def test_missing_reservation(self):
        api=API()
        self.assertEqual(write_or_reuse("mock",*OK[:2],"NO",api),"BLOCKED_RESERVATION")
        self.assertEqual(api.posts,0)
    def test_wrong_patch(self):
        api=API()
        def wrong(token,method,path,payload=None):
            if path.startswith("/compare/"):return {"files":[{"filename":"web/index.html","status":"modified"}]}
            return api(token,method,path,payload)
        self.assertEqual(write_or_reuse("mock",*OK,wrong),"BLOCKED_PATCH_SCOPE")
        self.assertEqual(api.posts,0)
    def test_missing_attestation_never_posts(self):
        api=API()
        self.assertEqual(write_or_reuse("mock",OK[0],"NO",OK[2],api),"BLOCKED_ATTESTATION")
        self.assertEqual(api.posts,0)
    def test_missing_token_never_posts(self):
        api=API()
        self.assertEqual(write_or_reuse("",*OK,api),"BLOCKED_TOKEN")
        self.assertEqual(api.posts,0)
    def test_wrong_base_draft_never_posts(self):
        api=API()
        def wrong(token,method,path,payload=None):
            if path.startswith("/pulls?"):
                return [{"draft":True,"base":{"ref":"samsung-remote-fix"},"head":{"ref":HEAD}}]
            return api(token,method,path,payload)
        self.assertEqual(write_or_reuse("mock",*OK,wrong),"BLOCKED_AMBIGUOUS_DUPLICATE")
        self.assertEqual(api.posts,0)
    def test_duplicate_drafts_never_post(self):
        api=API()
        def duplicate(token,method,path,payload=None):
            if path.startswith("/pulls?"):
                return [{"draft":True,"base":{"ref":BASE},"head":{"ref":HEAD}}]*2
            return api(token,method,path,payload)
        self.assertEqual(write_or_reuse("mock",*OK,duplicate),"BLOCKED_AMBIGUOUS_DUPLICATE")
        self.assertEqual(api.posts,0)
    def test_unverified_created_response_fails_closed(self):
        api=API()
        def bad_response(token,method,path,payload=None):
            if method=="POST":
                api.posts+=1
                return {"draft":False,"base":{"ref":BASE},"head":{"ref":HEAD}}
            return api(token,method,path,payload)
        self.assertEqual(write_or_reuse("mock",*OK,bad_response),"BLOCKED_UNVERIFIED_CREATE")
        self.assertEqual(api.posts,1)
if __name__=="__main__":unittest.main(verbosity=2)
