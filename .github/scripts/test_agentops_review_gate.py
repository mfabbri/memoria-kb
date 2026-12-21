import unittest

from agentops_review_gate import approved


def review(number, login, state, head="head"):
    return {"id": number, "user": {"login": login}, "state": state, "commit_id": head}


class ReviewGateTests(unittest.TestCase):
    def test_requires_independent_writer_on_current_head(self):
        self.assertFalse(approved([review(1, "author", "APPROVED")], "author", "head", {"author"}))
        self.assertFalse(approved([review(1, "other", "APPROVED", "old")], "author", "head", {"other"}))
        self.assertFalse(approved([review(1, "other", "APPROVED")], "author", "head", set()))
        self.assertTrue(approved([review(1, "other", "APPROVED")], "author", "head", {"other"}))

    def test_dismissal_and_changes_requested_block(self):
        reviews = [review(1, "other", "APPROVED"), review(2, "other", "DISMISSED")]
        self.assertFalse(approved(reviews, "author", "head", {"other"}))
        reviews = [review(1, "other", "APPROVED"), review(2, "third", "CHANGES_REQUESTED")]
        self.assertFalse(approved(reviews, "author", "head", {"other"}))

    def test_comment_does_not_replace_decisive_review(self):
        reviews = [review(1, "other", "APPROVED"), review(2, "other", "COMMENTED")]
        self.assertTrue(approved(reviews, "author", "head", {"other"}))


if __name__ == "__main__":
    unittest.main()
