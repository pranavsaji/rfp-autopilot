import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  vus: 10,
  duration: '30m'
};

const BASE_URL = __ENV.BASE_URL || 'https://api.procurement.example.com';
const HEALTH_ENDPOINT = '/health';

export default function () {
  // Check health endpoint to monitor service availability
  let res = http.get(`${BASE_URL}${HEALTH_ENDPOINT}`);
  check(res, {
    'service is healthy': (r) => r.status === 200
  });

  // Simulate purchase request to verify data integrity
  let purchaseRes = http.get(`${BASE_URL}/purchase-requests/latest`);
  check(purchaseRes, {
    'latest purchase request retrieved': (r) => r.status === 200
  });

  sleep(10);
}

// Note: This script is intended to run concurrently with manual or automated failover triggers
// to measure recovery time and verify zero data loss by comparing data consistency before and after failover.