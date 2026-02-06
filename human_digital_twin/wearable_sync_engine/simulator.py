"""
Wearable Data Simulator
Generates realistic physiological data (Heart Rate, SpO2, Steps, Sleep)
simulating a real-time stream from a connected device.
"""

import random
import time
from datetime import datetime
from typing import Dict, Any

class VitalsSimulator:
    def __init__(self):
        self.base_hr = 70
        self.base_spo2 = 98
        self.steps = 0
        self.last_update = time.time()
        self.is_active = False

    def start(self):
        """Start the simulation."""
        self.is_active = True
        self.last_update = time.time()

    def stop(self):
        """Stop the simulation."""
        self.is_active = False

    def get_current_vitals(self) -> Dict[str, Any]:
        """
        Generate next frame of vitals based on random fluctuations
        around a baseline to simulate realistic sensor data.
        """
        if not self.is_active:
            return {
                "status": "disconnected",
                "timestamp": datetime.now().isoformat()
            }

        # Calculate time delta
        now = time.time()
        delta = now - self.last_update
        self.last_update = now

        # Fluctuate Heart Rate (Brownian motion-ish)
        fluctuation = (random.random() - 0.5) * 5  # +/- 2.5 BPM
        self.base_hr = max(55, min(180, self.base_hr + fluctuation))
        
        # Fluctuate SpO2 (More stable)
        spo2_fluctuation = (random.random() - 0.5) * 0.5 # +/- 0.25 %
        self.base_spo2 = max(90, min(100, self.base_spo2 + spo2_fluctuation))

        # Increment steps (1 step every ~0.8 seconds if "walking")
        # Simulating a light walk
        if random.random() > 0.7:
            self.steps += 1

        return {
            "status": "connected",
            "timestamp": datetime.now().isoformat(),
            "heart_rate": int(self.base_hr),
            "spo2": round(self.base_spo2, 1),
            "steps": self.steps,
            "calories": int(self.steps * 0.04), # Rough estimate
            "device_battery": 85  # Static for now
        }

# Global instance
simulator = VitalsSimulator()
