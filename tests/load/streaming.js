import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const errorRate = new Rate('stream_errors');
const ttftTrend = Trend('time_to_first_token');
const totalDuration = Trend('stream_duration');

export const options = {
  stages: [
    { duration: '1m', target: 5 },
    { duration: '3m', target: 20 },
    { duration: '2m', target: 50 },
    { duration: '1m', target: 0 },
  ],
  thresholds: {
    stream_errors: ['rate<0.1'],
    time_to_first_token: ['p(95)<2000'],
    stream_duration: ['p(95)<30000'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_KEY = __ENV.API_KEY || 'qg_live_test_key';

const headers = {
  'Authorization': `Bearer ${API_KEY}`,
  'Content-Type': 'application/json',
  'Accept': 'text/event-stream',
};

export default function () {
  const payload = JSON.stringify({
    model: 'glm-4-flash',
    messages: [{ role: 'user', content: 'Write a short story about a robot.' }],
    max_tokens: 1024,
    temperature: 0.7,
    stream: true,
  });

  const startTime = new Date();
  let firstTokenTime = null;
  let tokenCount = 0;

  const res = http.post(`${BASE_URL}/v1/chat/completions`, JSON.stringify({
    model: 'glm-4-flash',
    messages: [{ role: 'user', content: 'Write a short story about a robot learning to paint.' }],
    max_tokens: 1024,
    temperature: 0.7,
    stream: true,
  }), {
    headers: {
      'Authorization': `Bearer ${__ENV.API_KEY || 'qg_live_test_key'}`,
      'Content-Type': 'application/json',
      'Accept': 'text/event-stream',
    },
    timeout: '60s',
    responseType: 'text',
  });

  const streamStart = new Date();
  
  if (res.status !== 200) {
    console.error(`Stream failed: ${res.status} - ${res.body}`);
    return;
  }

  const lines = res.body.split('\n');
  let firstToken = true;
  let tokenCount = 0;

  for (const line of lines) {
    if (line.startsWith('data: ')) {
      const data = line.slice(6);
      if (data === '[DONE]') break;
      
      try {
        const parsed = JSON.parse(data);
        if (parsed.choices && parsed.choices[0] && parsed.choices[0].delta && parsed.choices[0].delta.content) {
          if (firstToken) {
            ttftTrend.add(new Date() - streamStart);
            firstToken = false;
          }
          tokenCount++;
        }
      } catch (e) {
        // Skip parse errors
      }
    }

    const totalDuration = new Date() - streamStart;
    totalDuration.add(totalDuration);

    check(res, {
      'stream status 200': (r) => r.status === 200,
      'received tokens': () => tokenCount > 0,
      'TTFT < 2s': () => !firstToken || (new Date() - streamStart) < 2000,
    });

    sleep(Math.random() * 3 + 2);
  }
}
