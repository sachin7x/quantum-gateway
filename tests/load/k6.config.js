// k6 configuration for Quantum Gateway load testing

export const SCENARIOS = {
  // Smoke test - quick validation
  smoke: {
    executor: 'constant-vus',
    vus: 1,
    duration: '30s',
    env: { TEST_TYPE: 'smoke' },
  },

  // Load test - normal expected load
  load: {
    executor: 'ramping-vus',
    startVUs: 0,
    stages: [
      { duration: '2m', target: 10 },
      { duration: '5m', target: 50 },
      { duration: '10m', target: 50 },
      { duration: '2m', target: 100 },
      { duration: '5m', target: 100 },
      { duration: '2m', target: 0 },
    ],
    env: { TEST_TYPE: 'load' },
  },

  // Stress test - beyond normal capacity
  stress: {
    executor: 'ramping-vus',
    startVUs: 0,
    stages: [
      { duration: '2m', target: 50 },
      { duration: '5m', target: 100 },
      { duration: '10m', target: 200 },
      { duration: '5m', target: 300 },
      { duration: '5m', target: 500 },
      { duration: '5m', target: 0 },
    ],
    env: { TEST_TYPE: 'stress' },
  },

  // Spike test - sudden burst
  spike: {
    executor: 'ramping-vus',
    startVUs: 0,
    stages: [
      { duration: '10s', target: 100 },
      { duration: '1m', target: 100 },
      { duration: '10s', target: 500 },
      { duration: '1m', target: 500 },
      { duration: '10s', target: 100 },
      { duration: '1m', target: 100 },
      { duration: '10s', target: 0 },
    ],
    env: { TEST_TYPE: 'spike' },
  },

  // Soak test - long duration
  soak: {
    executor: 'constant-vus',
    vus: 50,
    duration: '2h',
    env: { TEST_TYPE: 'soak' },
  },

  // Streaming test
  streaming: {
    executor: 'ramping-vus',
    startVUs: 0,
    stages: [
      { duration: '1m', target: 5 },
      { duration: '3m', target: 20 },
      { duration: '5m', target: 50 },
      { duration: '2m', target: 0 },
    ],
    exec: 'streaming',
    env: { TEST_TYPE: 'streaming' },
  },
};

export const THRESHOLDS = {
  // HTTP metrics
  http_req_duration: ['p(95)<2000', 'p(99)<5000'],
  http_req_failed: ['rate<0.05'],
  http_reqs: ['rate>10'],
  
  // Custom metrics
  errors: ['rate<0.05'],
  checks: ['rate>0.95'],
  request_duration: ['p(95)<2000', 'p(99)<5000'],
  
  // Streaming metrics
  stream_errors: ['rate<0.1'],
  time_to_first_token: ['p(95)<2000'],
  stream_duration: ['p(95)<30000'],
  
  // Fallback metrics
  fallback_errors: ['rate<0.05'],
  fallback_latency: ['p(95)<5000'],
};

export const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
export const API_KEY = __ENV.API_KEY || 'qg_live_test_key';

export const MODELS = [
  'glm-4-flash',
  'qwen2.5-72b-instruct',
  'deepseek-v4.1-flash',
  'meta-llama/Meta-Llama-3.1-70B-Instruct',
  'nvidia/Nemotron-3-Ultra',
];

export const PROMPTS = [
  'Hello! How are you today?',
  'Write a Python function to calculate fibonacci numbers.',
  'Explain quantum computing in simple terms.',
  'What are the benefits of using microservices architecture?',
  'Write a short story about a robot learning to paint.',
  'Explain the difference between REST and GraphQL.',
  'How do you optimize database queries for performance?',
  'What is the CAP theorem in distributed systems?',
];

export const PROMPTS_STREAMING = [
  'Write a short story about a robot learning to paint.',
  'Explain the history of the Roman Empire.',
  'Write a Python script to scrape a website.',
  'Explain the theory of relativity in simple terms.',
  'Write a poem about the ocean.',
];

export const getRandomModel = () => {
  const models = [
    'glm-4-flash',
    'qwen2.5-72b-instruct',
    'deepseek-v4.1-flash',
    'meta-llama/Meta-Llama-3.1-70B-Instruct',
    'nvidia/Nemotron-3-Ultra',
  ];
  return models[Math.floor(Math.random() * models.length)];
};

export const getRandomPrompt = () => {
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
  return prompts[Math.floor(Math.random() * prompts.length)];
};
