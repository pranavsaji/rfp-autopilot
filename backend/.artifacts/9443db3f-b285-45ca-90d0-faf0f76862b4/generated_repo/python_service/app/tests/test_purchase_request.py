import unittest
from app.main import create_purchase_request, submit_purchase_request

class TestPurchaseRequest(unittest.TestCase):
    def test_create_purchase_request(self):
        pr = create_purchase_request(user_id='proc_officer_1', data={'item': 'Laptop', 'quantity': 1})
        self.assertIsNotNone(pr)
        self.assertEqual(pr['status'], 'draft')

    def test_submit_purchase_request(self):
        pr = create_purchase_request(user_id='proc_officer_1', data={'item': 'Laptop', 'quantity': 1})
        result = submit_purchase_request(pr['id'])
        self.assertTrue(result)
        # Verify status changed to submitted and approval workflow triggered
