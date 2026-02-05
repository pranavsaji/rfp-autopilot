import unittest
from unittest.mock import patch
from app.main import sync_with_financial_system

class TestFinancialSystemIntegration(unittest.TestCase):
    @patch('app.main.requests.post')
    def test_bidirectional_sync(self, mock_post):
        mock_post.return_value.status_code = 200
        response = sync_with_financial_system({'order_id': '1234', 'status': 'paid'})
        self.assertTrue(response)
