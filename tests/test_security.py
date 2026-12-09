import os
import unittest
from unittest.mock import patch

from voom_affiliate_mcp.security import paid_generation_readiness, validate_product_url


class ProductUrlValidationTests(unittest.TestCase):
    def test_accepts_shopee_https(self):
        result = validate_product_url("https://shopee.co.th/product/123")
        self.assertTrue(result["valid"])
        self.assertEqual(result["platform"], "shopee")
        self.assertFalse(result["fetched"])

    def test_accepts_lazada_https(self):
        self.assertEqual(
            validate_product_url("https://www.lazada.co.th/products/item"),
            {
                "valid": True,
                "platform": "lazada",
                "normalized_url": "https://www.lazada.co.th/products/item",
                "fetched": False,
            },
        )

    def test_rejects_http(self):
        self.assertFalse(validate_product_url("http://shopee.co.th/item")["valid"])

    def test_rejects_untrusted_host_and_local_ip(self):
        self.assertFalse(validate_product_url("https://example.com/item")["valid"])
        self.assertFalse(validate_product_url("https://127.0.0.1/admin")["valid"])

    def test_rejects_credentials_and_nonstandard_port(self):
        self.assertFalse(validate_product_url("https://user:pass@shopee.co.th/item")["valid"])
        self.assertFalse(validate_product_url("https://shopee.co.th:8443/item")["valid"])

    def test_rejects_empty_and_oversized_input(self):
        self.assertFalse(validate_product_url(" ")["valid"])
        self.assertFalse(validate_product_url("https://shopee.co.th/" + "a" * 2050)["valid"])


class CostSafetyTests(unittest.TestCase):
    def test_paid_generation_is_never_enabled_by_readiness_probe(self):
        with patch.dict(os.environ, {"VOOM_ALLOW_PAID_GENERATION": "true", "GEMINI_API_KEY": "x", "FAL_KEY": "y"}):
            result = paid_generation_readiness()
        self.assertFalse(result["ready"])
        self.assertFalse(result["execution_enabled"])
        self.assertFalse(result["external_calls_made"])


if __name__ == "__main__":
    unittest.main()
