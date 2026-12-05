import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const errorRate = new Rate('models_errors');
const latency = Trend('models_latency');

export const options = {
  stages: [
    { duration: '30s', target: 10 },
    { duration: '1m', target: 50 },
    { duration: '30s', target: 100 },
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    models_errors: ['rate<0.01'],
    models_latency: ['p(95)<500', 'p(99)<1000'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_KEY = __ENV.API_KEY || 'qg_live_test_key';

const headers = {
  'Authorization': `Bearer ${API_KEY}`,
  'Content-Type': 'application/json',
};

export default function () {
  const startTime = new Date();
  
  const res = http.get(`${BASE_URL}/v1/models`, {
    headers: headers,
    timeout: '10s',
  });

  const duration = new Date() - startTime;
  
  const success = check(res, {
    'status is 200': (r) => r.status === 200,
    'has data array': (r) => {
      try {
        const body = JSON.parse(r.body);
        return Array.isArray(body.data);
      } catch (e) {
        return false;
      }
    },
    'latency < 500ms': () => (new Date() - startTime) < 500,
  });

  if (!success) {
    console.error(`Models request failed: ${res.status} - ${res.body}`);
  }
  
  sleep(Math.random() * 0.5 + 0.1);
}
