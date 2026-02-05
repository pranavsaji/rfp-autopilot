import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  stages: [
    { duration: '5m', target: 100 }, // ramp-up to 100 users
    { duration: '15m', target: 100 }, // sustain 100 users
    { duration: '5m', target: 0 } // ramp-down
  ],
  thresholds: {
    'http_req_duration': ['p(95)<120000'], // 95% requests under 2 minutes
    'http_req_failed': ['rate<0.01']
  }
};

const BASE_URL = __ENV.BASE_URL || 'https://api.procurement.example.com';
const PURCHASE_ENDPOINT = '/purchase-requests';
const AUTH_TOKEN = __ENV.AUTH_TOKEN || 'Bearer exampletoken';

export default function () {
  let payload = JSON.stringify({
    vendorId: 'vendor123',
    items: [
      { productId: 'prod001', quantity: 10 },
      { productId: 'prod002', quantity: 5 }
    ],
    requestedBy: 'user123'
  });

  let params = {
    headers: {
      'Content-Type': 'application/json',
      'Authorization': AUTH_TOKEN
    }
  };

  let res = http.post(`${BASE_URL}${PURCHASE_ENDPOINT}`, payload, params);

  check(res, {
    'status is 201': (r) => r.status === 201,
    'response time < 2 minutes': (r) => r.timings.duration < 120000
  });

  sleep(1);
}
