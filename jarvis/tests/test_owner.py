import unittest

from jarvis.server.owner import Owner


class OwnerTest(unittest.TestCase):
    def test_only_verified_gateway_owner_and_required_scope(self):
        owner = Owner("issuer", "me")
        claims = {"iss": "issuer", "sub": "me"}
        with self.assertRaises(PermissionError):
            owner.from_gateway({"body": {"claims": claims}}, scope="jarvis/access")
        jwt = {"claims": claims, "scopes": ["jarvis/access"]}
        event = {"requestContext": {"authorizer": {"jwt": jwt}}}
        self.assertEqual(owner.from_gateway(event, scope="jarvis/access"), claims)
        with self.assertRaises(PermissionError):
            owner.from_gateway(event, scope="jarvis/admin")
        jwt["claims"] = {**claims, "sub": "other"}
        with self.assertRaises(PermissionError):
            owner.from_gateway(event, scope="jarvis/access")
