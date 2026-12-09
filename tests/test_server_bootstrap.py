import asyncio
import os
import unittest
from unittest.mock import patch

from voom_affiliate_mcp.server import build_server


class MCPBootstrapTests(unittest.TestCase):
    def test_local_stdio_server_builds_without_secrets(self):
        with patch.dict(os.environ, {"VOOM_MCP_TRANSPORT": "stdio"}, clear=False):
            server = build_server()
        self.assertIsNotNone(server)


    def test_instagram_tools_are_registered_in_mcp_catalog(self):
        with patch.dict(os.environ, {"VOOM_MCP_TRANSPORT": "stdio"}, clear=False):
            server = build_server()
        tools = asyncio.run(server.list_tools())
        tool_names = {tool.name for tool in tools}
        self.assertTrue({
            "instagram_account_preflight",
            "instagram_reel_prepare",
            "instagram_reel_publish_readiness",
        }.issubset(tool_names))

    def test_remote_server_fails_closed_without_identity_provider_config(self):
        env = {
            "VOOM_MCP_TRANSPORT": "streamable-http",
            "VOOM_MCP_AUTH_ISSUER_URL": "",
            "VOOM_MCP_AUTH_JWKS_URL": "",
            "VOOM_MCP_AUTH_AUDIENCE": "",
            "VOOM_MCP_RESOURCE_URL": "",
        }
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "Remote MCP is disabled"):
                build_server()

    def test_remote_server_builds_with_oidc_configuration(self):
        env = {
            "VOOM_MCP_TRANSPORT": "streamable-http",
            "VOOM_MCP_AUTH_ISSUER_URL": "https://identity.example.test/",
            "VOOM_MCP_AUTH_JWKS_URL": "https://identity.example.test/.well-known/jwks.json",
            "VOOM_MCP_AUTH_AUDIENCE": "voom-affiliate-mcp",
            "VOOM_MCP_RESOURCE_URL": "https://affiliate-mcp.example.test/mcp",
            "VOOM_MCP_REQUIRED_SCOPE": "affiliate:tools",
        }
        with patch.dict(os.environ, env, clear=False):
            server = build_server()
        self.assertIsNotNone(server)


if __name__ == "__main__":
    unittest.main()
