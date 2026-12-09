import unittest

from voom_affiliate_mcp.instagram_policy import (
    instagram_account_preflight,
    instagram_reel_prepare,
    instagram_reel_publish_readiness,
)


class InstagramReadOnlyPolicyTests(unittest.TestCase):
    def test_personal_account_is_blocked_without_external_calls(self):
        result = instagram_account_preflight("Personal")
        self.assertEqual(result["status"], "blocked_account_type")
        self.assertFalse(result["api_eligible_type"])
        self.assertFalse(result["external_calls_made"])
        self.assertFalse(result["publishing_enabled"])

    def test_creator_is_only_a_target_type_not_verified_connection(self):
        result = instagram_account_preflight("Creator")
        self.assertTrue(result["api_eligible_type"])
        self.assertEqual(result["status"], "professional_type_selected")
        self.assertFalse(result["oauth_started"])
        self.assertFalse(result["publishing_enabled"])
        self.assertFalse(result["account_verified"])
        self.assertFalse(result["api_connection_allowed"])

    def test_unknown_type_requires_owner_confirmation(self):
        result = instagram_account_preflight("unknown")
        self.assertEqual(result["status"], "needs_owner_confirmation")
        self.assertFalse(result["api_eligible_type"])
        self.assertFalse(result["api_connection_allowed"])

    def test_reel_prepare_is_local_draft_only(self):
        result = instagram_reel_prepare("  My Reel  ", "  Caption   text ")
        self.assertTrue(result["success"])
        self.assertEqual(result["draft"], {"title": "My Reel", "caption": "Caption text"})
        self.assertFalse(result["uploaded"])
        self.assertFalse(result["published"])
        self.assertFalse(result["external_calls_made"])

    def test_publish_is_hard_disabled(self):
        result = instagram_reel_publish_readiness()
        self.assertFalse(result["ready"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["publishing_enabled"])
        self.assertTrue(result["approval_required"])


if __name__ == "__main__":
    unittest.main()
