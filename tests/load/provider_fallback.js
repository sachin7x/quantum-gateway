import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const errorRate = new Rate('fallback_errors');
const latency = Trend('fallback_latency');
const fallbackCount = new Counter('fallback_triggered');

export const options = {
  stages: [
    { duration: '30s', target: 5 },
    { duration: '1m', target: 20 },
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    fallback_errors: ['rate<0.05'],
    fallback_latency: ['p(95)<5000'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_KEY = __ENV.API_KEY || 'qg_live_test_key';

const headers = {
  'Authorization': `Bearer ${API_KEY}`,
  'Content-Type': 'application/json',
};

// Test with a model that might trigger fallback
const testModels = [
  'glm-4-flash',
  'qwen2.5-72b-instruct',
  'deepseek-v4.1-flash',
  'non-existent-model-for-fallback-test',
];

export default function () {
  const model = __ENV.TEST_MODEL || 'glm-4-flash';
  
  const payload = JSON.stringify({
    model: model,
    messages: [{ role: 'user', content: 'Hello! This is a fallback test.' }],
    max_tokens: 100,
    temperature: 0.7,
    stream: false,
  });

  const startTime = new Date();
  
  const res = http.post(`${BASE_URL}/v1/chat/completions`, JSON.stringify({
    model: model,
    messages: [{ role: 'user', content: 'Hello! This is a fallback test.' }],
    max_tokens: 100,
    temperature: 0.7,
    stream: false,
  }), {
    headers: {
      'Authorization': `Bearer ${__ENV.API_KEY || 'qg_live_test_key'}`,
      'Content-Type': 'application/json',
    },
    timeout: '30s',
  });

  const duration = new Date() - startTime;
  
  const success = check(res, {
    'status is 200 or 502/503': (r) => [200, 502, 503].includes(r.status),
    'has response': (r) => r.body && r.body.length > 0,
    'latency < 10s': () => (new Date() - startTime) < 10000,
  });

  if (res.status === 502 || res.status === 503) {
    fallbackCount.add(1);
  }

  if (!success) {
    console.error(`Fallback test failed: ${res.status} - ${res.body}`);
  }
  
  sleep(1);
}
