import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const requestDuration = Trend('request_duration');
const requestCount = Counter('requests_total');

// Test configuration
export const options = {
  stages: [
    { duration: '2m', target: 10 },    // Ramp up
    { duration: '5m', target: 50 },    // Steady load
    { duration: '2m', target: 100 },   // Stress test
    { duration: '5m', target: 100 },   // Sustained load
    { duration: '2m', target: 200 },   // Peak load
    { duration: '1m', target: 0 },     // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<2000', 'p(99)<5000'],
    http_req_failed: ['rate<0.05'],
    errors: ['rate<0.05'],
    checks: ['rate>0.95'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_KEY = __ENV.API_KEY || 'qg_live_test_key';

const headers = {
  'Authorization': `Bearer ${API_KEY}`,
  'Content-Type': 'application/json',
};

const models = [
  'glm-4-flash',
  'qwen2.5-72b-instruct',
  'deepseek-v4.1-flash',
  'meta-llama/Meta-Llama-3.1-70B-Instruct',
  'nvidia/Nemotron-3-Ultra',
];

const prompts = [
  'Hello! How are you today?',
  'Write a Python function to calculate fibonacci numbers.',
  'Explain quantum computing in simple terms.',
  'What are the benefits of using microservices architecture?',
  'Write a short story about a robot learning to paint.',
  'Explain the difference between REST and GraphQL.',
  'How do you optimize database queries for performance?',
  'What is the CAP theorem in distributed systems?',
];

export default function () {
  const model = models[Math.floor(Math.random() * models.length)];
  const prompt = prompts[Math.floor(Math.random() * prompts.length)];

  const payload = JSON.stringify({
    model: model,
    messages: [{ role: 'user', content: prompt }],
    max_tokens: 512,
    temperature: 0.7,
    stream: false,
  });

  const startTime = new Date();

  const res = http.post(`${BASE_URL}/v1/chat/completions`, payload, {
    headers: headers,
    timeout: '60s',
  });

  const duration = new Date() - startTime;
  requestDuration.add(duration);
  requestCount.add(1);

  const success = check(res, {
    'status is 200': (r) => r.status === 200,
    'has choices': (r) => {
      try {
        const body = JSON.parse(r.body);
        return body.choices && body.choices.length > 0;
      } catch (e) {
        return false;
      }
    },
    'latency < 5s': (r) => duration < 5000,
  });

  errorRate.add(!success);

  if (!success) {
    console.error(`Request failed: ${res.status} - ${res.body}`);
  }

  sleep(Math.random() * 2 + 1); // Sleep 1-3 seconds between requests
}

export function handleSummary(data) {
  return {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }),
    'summary.json': JSON.stringify(data, null, 2),
  };
}

function textSummary(data, options = {}) {
  const indent = options.indent || '';
  const colors = options.enableColors;
  
  let output = '\n';
  output += `${indent}=== Load Test Summary ===\n\n`;
  output += `${indent}Total Requests: ${data.metrics.http_reqs?.values?.count || 0}\n`;
  output += `${indent}Failed Requests: ${data.metrics.http_req_failed?.values?.passes || 0}\n`;
  output += `${indent}Error Rate: ${(data.metrics.http_req_failed?.values?.rate * 100).toFixed(2)}%\n`;
  output += `${indent}Avg Duration: ${data.metrics.http_req_duration?.values?.avg?.toFixed(2)}ms\n`;
  output += `${indent}p95 Duration: ${data.metrics.http_req_duration?.values?.['p(95)']?.toFixed(2)}ms\n`;
  output += `${indent}p99 Duration: ${data.metrics.http_req_duration?.values?.['p(99)']?.toFixed(2)}ms\n`;
  output += `${indent}Max Duration: ${data.metrics.http_req_duration?.values?.max?.toFixed(2)}ms\n\n`;
  
  output += `${indent}Checks:\n`;
  for (const [name, check] of Object.entries(data.checks)) {
    const rate = (check.passes / (check.passes + check.fails) * 100).toFixed(2);
    output += `${indent}  ${name}: ${rate}% (${check.passes}/${check.passes + check.fails})\n`;
  }
  
  return output;
}
