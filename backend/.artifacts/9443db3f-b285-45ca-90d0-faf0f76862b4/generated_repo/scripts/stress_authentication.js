import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  stages: [
    { duration: '2m', target: 200 }, // ramp-up to 200 users
    { duration: '10m', target: 200 }, // sustain 200 users
    { duration: '2m', target: 0 } // ramp-down
  ],
  thresholds: {
    'http_req_failed': ['rate<0.01'],
    'http_req_duration': ['p(95)<5000']
  }
};

const BASE_URL = __ENV.BASE_URL || 'https://auth.procurement.example.com';
const AUTH_ENDPOINT = '/auth/login';

export default function () {
  let payload = JSON.stringify({
    username: `user${__VU}`,
    password: 'Password123!'
  });

  let params = {
    headers: {
      'Content-Type': 'application/json'
    }
  };

  let res = http.post(`${BASE_URL}${AUTH_ENDPOINT}`, payload, params);

  check(res, {
    'login succeeded': (r) => r.status === 200 && r.json('mfaRequired') === true
  });

  // Simulate MFA step (TOTP or hardware token validation)
  if (res.json('mfaRequired')) {
    let mfaPayload = JSON.stringify({
      token: '123456' // example TOTP code
    });
    let mfaRes = http.post(`${BASE_URL}/auth/mfa`, mfaPayload, params);
    check(mfaRes, {
      'MFA succeeded': (r) => r.status === 200
    });
  }

  sleep(1);
}
