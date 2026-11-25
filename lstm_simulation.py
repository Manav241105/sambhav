import asyncio
import random
from typing import Dict, List
import logging

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logging.warning("torch not installed. Using fallback LSTM simulation logic.")

from app_state import app_state, DashboardEvent
from diagnosis_orchestrator import get_orchestrator
import random

# Optional PyTorch LSTM definition for actual ML embedding
if TORCH_AVAILABLE:
    class LSTMRULPredictor(nn.Module):
        def __init__(self, input_size=10, hidden_size=64, num_layers=2):
            super().__init__()
            self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
            self.fc = nn.Linear(hidden_size, 1)
        
        def forward(self, x):
            lstm_out, _ = self.lstm(x)
            last_output = lstm_out[:, -1, :]
            rul = self.fc(last_output)
            return rul

class SimulationEngine:
    """
    Live Telemetry Simulation Engine
    Progressively degrades a vehicle component to trigger AI Orchestrator alerts.
    """
    def __init__(self):
        self._active_simulations = set()
        self.orchestrator = get_orchestrator()

    async def start_degradation_simulation(self, vehicle_id: str, component: str = None, step_seconds: int = 5):
        """
        Starts a background task that degrades the specified component over time.
        The component is chosen at RANDOM every run from: battery, brake_pads,
        coolant_system, engine. Every 'step_seconds' the AI orchestrator is
        triggered to re-analyse the live data.
        """
        # ── Random component selection ──────────────────────────────────────
        VALID_COMPONENTS = ["battery", "brake_pads", "coolant_system", "engine"]
        if not component:
            component = random.choice(VALID_COMPONENTS)

        if vehicle_id in self._active_simulations:
            print(f"Simulation already running for {vehicle_id}")
            return

        vehicle = app_state.get_vehicle(vehicle_id)
        if not vehicle:
            raise ValueError(f"Vehicle {vehicle_id} not found.")

        self._active_simulations.add(vehicle_id)
        print(f"🚀 [SIMULATION] Started live degradation for {vehicle_id} — randomly targeting: {component}.")

        # Baseline telematics (merge with whatever is already stored)
        telematics = {
            "battery_voltage_v": 12.6,
            "brake_pad_mm":      5.0,
            "coolant_temp_c":    90.0,
            "tire_pressure_psi": 32.0,
            "engine_load_pct":   20.0,
            **vehicle.get("telematics", {}),
        }

        step = 0
        try:
            while vehicle_id in self._active_simulations:
                step += 1
                print(f"🕒 [SIMULATION] Step {step} for {vehicle_id} — degrading {component}...")

                # ── Apply component-specific degradation ───────────────────
                if component == "battery":
                    telematics["battery_voltage_v"] = max(
                        9.0,
                        telematics["battery_voltage_v"] - random.uniform(0.8, 1.8)
                    )

                elif component == "brake_pads":       # was incorrectly "brakes"
                    telematics["brake_pad_mm"] = max(
                        0.5,
                        telematics["brake_pad_mm"] - random.uniform(0.3, 0.6)
                    )

                elif component == "coolant_system":   # was incorrectly "coolant"
                    telematics["coolant_temp_c"] = min(
                        135.0,
                        telematics["coolant_temp_c"] + random.uniform(3.0, 7.0)
                    )

                elif component == "engine":           # new component
                    telematics["engine_load_pct"] = min(
                        100.0,
                        telematics["engine_load_pct"] + random.uniform(8.0, 15.0)
                    )
                    telematics["coolant_temp_c"] = min(
                        135.0,
                        telematics["coolant_temp_c"] + random.uniform(1.5, 4.0)
                    )

                # Add realistic noise to other sensors
                if component != "engine":
                    telematics["engine_load_pct"] = random.uniform(20.0, 60.0)

                # ── Persist updated telematics ─────────────────────────────
                vehicle["telematics"] = telematics
                app_state.upsert_vehicle(vehicle_id, vehicle)

                # Broadcast raw telemetry so dials update in real-time
                app_state._broadcast(DashboardEvent.make(
                    "VEHICLE_UPDATED",
                    {"vehicle_id": vehicle_id, "telematics": telematics, "degrading_component": component}
                ))

                # ── Trigger full AI Diagnosis Orchestrator ─────────────────
                print(f"🧠 [SIMULATION] Triggering AI Diagnosis for {vehicle_id}...")
                try:
                    diagnosis_result = await self.orchestrator.run_diagnosis(vehicle_id)
                    severity = diagnosis_result.get("severity", "LOW")

                    if severity in ["CRITICAL", "HIGH"]:
                        print(f"🚨 [SIMULATION] AI caught the anomaly on '{component}'! Stopping simulation.")
                        self._active_simulations.discard(vehicle_id)
                        break

                except Exception as ai_e:
                    print(f"⚠️  [SIMULATION] AI Analysis error: {ai_e}")

                await asyncio.sleep(step_seconds)

        except asyncio.CancelledError:
            print(f"🚫 [SIMULATION] Cancelled for {vehicle_id}")
        finally:
            self._active_simulations.discard(vehicle_id)

    def stop_simulation(self, vehicle_id: str):
        if vehicle_id in self._active_simulations:
            self._active_simulations.remove(vehicle_id)
            print(f"🛑 [SIMULATION] Stopped for {vehicle_id}")

simulation_engine = SimulationEngine()
