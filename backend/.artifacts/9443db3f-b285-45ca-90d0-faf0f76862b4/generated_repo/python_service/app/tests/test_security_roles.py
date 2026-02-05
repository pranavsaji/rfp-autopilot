import unittest
from app.main import get_user_roles, access_module

class TestSecurityRoles(unittest.TestCase):
    def test_unauthorized_access(self):
        roles = get_user_roles('user_no_access')
        self.assertNotIn('Procurement Officer', roles)
        self.assertFalse(access_module('user_no_access', 'PurchaseRequestForm'))
