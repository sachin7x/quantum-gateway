#!/bin/bash

# Quantum Gateway Load Test Runner

set -e

# Configuration
BASE_URL=${BASE_URL:-http://localhost:8000}
API_KEY=${API_KEY:-qg_live_test_key}
SCENARIO=${1:-load}
K6_BIN=${K6_BIN:-k6}

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Quantum Gateway Load Test Runner ===${NC}"
echo -e "${BLUE}Scenario: ${SCENARIO}${NC}"
echo -e "${BLUE}Base URL: ${BASE_URL}${NC}"
echo -e "${BLUE}API Key: ${API_KEY:0:20}...${NC}"
echo ""

# Check if k6 is installed
if ! command -v ${K6_BIN} &> /dev/null; then
    echo -e "${RED}Error: k6 is not installed. Please install k6 first.${NC}"
    echo "  macOS: brew install k6"
    echo "  Linux: sudo apt-get install k6"
    echo "  Or download from: https://k6.io/docs/getting-started/installation/"
    exit 1
fi

# Check if gateway is reachable
echo -e "${YELLOW}Checking gateway availability...${NC}"
if ! curl -s -f "${BASE_URL}/health" > /dev/null; then
    echo -e "${RED}Error: Gateway not reachable at ${BASE_URL}${NC}"
    echo "Make sure the gateway is running and accessible."
    exit 1
fi
echo -e "${GREEN}Gateway is healthy!${NC}"
echo ""

# Run the selected scenario
case "${SCENARIO}" in
  smoke)
    echo -e "${BLUE}Running smoke test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      --scenario smoke tests/load/chat_completion.js
    ;;
  load)
    echo -e "${BLUE}Running load test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/chat_completion.js
    ;;
  stress)
    echo -e "${BLUE}Running stress test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      --scenario stress tests/load/chat_completion.js
    ;;
  spike)
    echo -e "${BLUE}Running spike test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      --scenario spike tests/load/chat_completion.js
    ;;
  soak)
    echo -e "${BLUE}Running soak test (2 hours)...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      --scenario soak tests/load/chat_completion.js
    ;;
  streaming)
    echo -e "${BLUE}Running streaming test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/streaming.js
    ;;
  models)
    echo -e "${BLUE}Running models endpoint test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/models.js
    ;;
  fallback)
    echo -e "${BLUE}Running provider fallback test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/provider_fallback.js
    ;;
  all)
    echo -e "${BLUE}Running all tests sequentially...${NC}"
    echo -e "${YELLOW}Running smoke test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      --scenario smoke tests/load/chat_completion.js
    
    echo -e "${YELLOW}Running models test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/models.js
    
    echo -e "${YELLOW}Running fallback test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/provider_fallback.js
    
    echo -e "${YELLOW}Running load test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/chat_completion.js
    
    echo -e "${YELLOW}Running streaming test...${NC}"
    k6 run --env BASE_URL="${BASE_URL}" --env API_KEY="${API_KEY}" \
      tests/load/streaming.js
    ;;
  *)
    echo -e "${RED}Unknown scenario: ${SCENARIO}${NC}"
    echo "Available scenarios: smoke, load, stress, spike, soak, streaming, models, fallback, all"
    exit 1
    ;;
esac

echo ""
echo -e "${GREEN}=== Load test completed! ===${NC}"
