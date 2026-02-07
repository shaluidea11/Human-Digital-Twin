// k6 Load Test Script
// Run with: k6 run k6_load_test.js

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const simulationLatency = new Trend('simulation_latency');
const interactionCheckLatency = new Trend('interaction_check_latency');
const errorRate = new Rate('errors');

// Test configuration
export const options = {
    stages: [
        { duration: '30s', target: 10 },   // Warm-up
        { duration: '1m', target: 50 },    // Ramp-up
        { duration: '2m', target: 100 },   // Peak load
        { duration: '30s', target: 0 },    // Cool-down
    ],
    thresholds: {
        http_req_duration: ['p(95)<500'],  // 95% of requests under 500ms
        errors: ['rate<0.01'],              // Less than 1% error rate
    },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// Drug lists for testing
const DRUGS = ['metoprolol', 'lisinopril', 'furosemide', 'amlodipine', 'warfarin'];
const SCENARIOS = ['elderly_polypharmacy', 'heart_failure', 'diabetic_ckd'];

export default function () {
    // Randomly select test type
    const testType = Math.random();

    if (testType < 0.3) {
        // Health check (30%)
        healthCheck();
    } else if (testType < 0.5) {
        // Drug recognition (20%)
        recognizeDrug();
    } else if (testType < 0.7) {
        // Interaction check (20%)
        checkInteractions();
    } else if (testType < 0.9) {
        // Clinical coverage (20%)
        getClinicalCoverage();
    } else {
        // Demo simulation (10%)
        runDemoSimulation();
    }

    sleep(1);
}

function healthCheck() {
    const res = http.get(`${BASE_URL}/api/v1/health/`);
    check(res, { 'health check status 200': (r) => r.status === 200 });
    if (res.status !== 200) errorRate.add(1);
}

function recognizeDrug() {
    const drug = DRUGS[Math.floor(Math.random() * DRUGS.length)];
    const res = http.get(`${BASE_URL}/api/v1/clinical_coverage/recognize/${drug}`);
    check(res, { 'drug recognition status 200': (r) => r.status === 200 });
    if (res.status !== 200) errorRate.add(1);
}

function checkInteractions() {
    const numDrugs = Math.floor(Math.random() * 3) + 2;
    const drugs = [];
    for (let i = 0; i < numDrugs; i++) {
        drugs.push(DRUGS[Math.floor(Math.random() * DRUGS.length)]);
    }

    const start = Date.now();
    const res = http.post(
        `${BASE_URL}/api/v1/clinical_coverage/interactions`,
        JSON.stringify({ drugs: drugs }),
        { headers: { 'Content-Type': 'application/json' } }
    );
    interactionCheckLatency.add(Date.now() - start);

    check(res, { 'interaction check status 200': (r) => r.status === 200 });
    if (res.status !== 200) errorRate.add(1);
}

function getClinicalCoverage() {
    const res = http.get(`${BASE_URL}/api/v1/clinical_coverage/`);
    check(res, { 'clinical coverage status 200': (r) => r.status === 200 });
    if (res.status !== 200) errorRate.add(1);
}

function runDemoSimulation() {
    const scenario = SCENARIOS[Math.floor(Math.random() * SCENARIOS.length)];

    const start = Date.now();
    const res = http.post(`${BASE_URL}/api/v1/demo/run/${scenario}`);
    simulationLatency.add(Date.now() - start);

    check(res, { 'simulation status 200': (r) => r.status === 200 });
    if (res.status !== 200) errorRate.add(1);
}

// Summary output for investors
export function handleSummary(data) {
    return {
        'stdout': JSON.stringify({
            summary: 'Load Test Results',
            total_requests: data.metrics.http_reqs.values.count,
            avg_latency_ms: data.metrics.http_req_duration.values.avg.toFixed(2),
            p95_latency_ms: data.metrics.http_req_duration.values['p(95)'].toFixed(2),
            error_rate: (data.metrics.errors?.values?.rate || 0).toFixed(4),
            simulation_avg_ms: data.metrics.simulation_latency?.values?.avg?.toFixed(2) || 'N/A',
            interaction_avg_ms: data.metrics.interaction_check_latency?.values?.avg?.toFixed(2) || 'N/A',
        }, null, 2),
    };
}
