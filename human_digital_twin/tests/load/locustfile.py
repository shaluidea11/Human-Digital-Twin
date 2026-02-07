"""
Locust Load Test Script.

Demonstrates scalability testing infrastructure.
Run with: locust -f locustfile.py --host=http://localhost:8000
"""
from locust import HttpUser, task, between
import json
import random


class DigitalTwinUser(HttpUser):
    """Simulates a user interacting with the Digital Twin API."""
    
    wait_time = between(1, 3)  # 1-3 seconds between requests
    
    def on_start(self):
        """Setup before user starts making requests."""
        self.patient_ids = [f"patient_{i}" for i in range(100)]
        self.drugs = ["metoprolol", "lisinopril", "furosemide", "amlodipine", "warfarin"]
    
    @task(3)
    def health_check(self):
        """Basic health check - high frequency."""
        self.client.get("/api/v1/health/")
    
    @task(2)
    def get_clinical_coverage(self):
        """Check clinical coverage stats."""
        self.client.get("/api/v1/clinical_coverage/")
    
    @task(2)
    def recognize_drug(self):
        """Drug recognition request."""
        drug = random.choice(self.drugs)
        self.client.get(f"/api/v1/clinical_coverage/recognize/{drug}")
    
    @task(1)
    def check_interactions(self):
        """Check drug interactions."""
        drugs = random.sample(self.drugs, k=random.randint(2, 4))
        self.client.post(
            "/api/v1/clinical_coverage/interactions",
            json={"drugs": drugs}
        )
    
    @task(1)
    def run_demo_scenario(self):
        """Run a demo simulation."""
        scenarios = ["elderly_polypharmacy", "heart_failure", "diabetic_ckd"]
        scenario = random.choice(scenarios)
        self.client.post(f"/api/v1/demo/run/{scenario}")
    
    @task(1)
    def get_system_metrics(self):
        """Check system metrics."""
        self.client.get("/api/v1/system/metrics")


class HeavySimulationUser(HttpUser):
    """User that runs heavy simulation workloads."""
    
    wait_time = between(5, 10)
    
    @task
    def run_cohort_simulation(self):
        """Run cohort simulation (heavy)."""
        self.client.post(
            "/api/v1/cohort/simulate",
            json={
                "cohort_size": 10,
                "drugs": ["metoprolol", "lisinopril"],
                "duration_hours": 72
            }
        )


# Test configuration for different scenarios
LOAD_STAGES = [
    {"duration": 60, "users": 10, "spawn_rate": 2},   # Warm-up
    {"duration": 120, "users": 50, "spawn_rate": 5},  # Ramp-up
    {"duration": 180, "users": 100, "spawn_rate": 10}, # Peak load
    {"duration": 60, "users": 50, "spawn_rate": 5},   # Cool-down
]
