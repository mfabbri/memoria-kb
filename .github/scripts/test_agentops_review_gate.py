import unittest

from agentops_review_gate import authorized


def comment(login, association, body):
    return {"user": {"login": login}, "author_association": association, "body": body}


class AuthorizationTests(unittest.TestCase):
    def test_owner_exact_pr_and_head(self):
        marker = "AgentOps-Owner-Authorization: PR 17 SHA head"
        self.assertTrue(authorized([comment("owner", "OWNER", marker)], "owner", "17", "head"))
        self.assertFalse(authorized([comment("other", "OWNER", marker)], "owner", "17", "head"))
        self.assertFalse(authorized([comment("owner", "COLLABORATOR", marker)], "owner", "17", "head"))
        self.assertFalse(authorized([comment("owner", "OWNER", marker)], "owner", "16", "head"))
        self.assertFalse(authorized([comment("owner", "OWNER", marker)], "owner", "17", "new"))

    def test_marker_must_be_a_complete_line(self):
        marker = "AgentOps-Owner-Authorization: PR 17 SHA head"
        self.assertFalse(authorized([comment("owner", "OWNER", "quoted: " + marker)], "owner", "17", "head"))


if __name__ == "__main__":
    unittest.main()
