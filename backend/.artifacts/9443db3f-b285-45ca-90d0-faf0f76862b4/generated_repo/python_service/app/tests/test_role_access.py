import unittest
from app.main import check_user_access, assign_role

class TestRoleBasedAccess(unittest.TestCase):
    def test_role_assignment_and_access(self):
        assign_role('user123', 'Procurement Officer')
        self.assertTrue(check_user_access('user123', 'PurchaseRequestForm'))
        self.assertFalse(check_user_access('user123', 'AdminPanel'))
