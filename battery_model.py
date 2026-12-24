"""The battery model: one cell, its voltage and its temperature.

Voltage:      V = resting voltage - I*R0 - V1 - V2
    R0        voltage drop that appears at once
    V1, V2    voltage drops that build up and fade slowly (the two RC pairs)
Temperature:  heat stored = heat made - heat lost to the air

Current is positive when the cell is discharging. Every time step is 1 second.
"""
import json
from pathlib import Path

import numpy as np

folder = Path(__file__).parent


def load_test(data, name):
    """Return current, voltage, temperature and state of charge for one test."""
    current, voltage, temperature = (
        data[f"{name}_{column}"].astype(float)
        for column in ("current_A", "voltage_V", "temperature_C"))
    used = float(data[f"{name}_used_Ah"]) + np.cumsum(current) / 3600
    return current, voltage, temperature, 1 - used / float(data["capacity_Ah"])


def load_parameters():
    return json.loads((folder / "parameters.json").read_text())


class Cell:
    """A cell that remembers its state and moves forward one second at a time."""

    def __init__(self, p, charge=1.0, temperature=25.0, air=25.0, cooling=1.0):
        self.p, self.charge = p, charge
        self.temperature, self.air = temperature, air
        self.cooling = cooling                   # 1 = as in the lab, 0 = no cooling at all
        self.drops = [0.0] * len(p["time_constants_s"])

    def look_up(self):
        """Resting voltage and resistances at the present state of charge."""
        p = self.p
        resting = np.interp(self.charge, p["ocv_charge"], p["ocv_V"])
        R0 = np.interp(self.charge, p["knots"], p["R0_ohm"])
        R = [np.interp(self.charge, p["knots"], r) for r in p["R_ohm"]]
        return resting, R0, R

    def voltage(self, current):
        """Voltage for a current, without moving time forward."""
        resting, R0, _ = self.look_up()
        return resting - current * R0 - sum(self.drops)

    def step(self, current):
        """Apply a current for one second and return the voltage."""
        p = self.p
        self.charge -= current / 3600 / p["capacity_Ah"]
        resting, R0, R = self.look_up()
        for i, tau in enumerate(p["time_constants_s"]):
            keep = np.exp(-1 / tau)
            self.drops[i] = keep * self.drops[i] + (1 - keep) * current * R[i]
        voltage = resting - current * R0 - sum(self.drops)
        heat = current * (resting - voltage)     # watts
        lost = self.cooling * p["cooling_W_per_K"] * (self.temperature - self.air)
        self.temperature += (heat - lost) / p["heat_capacity_J_per_K"]
        return voltage


def simulate(p, current, start_charge, start_temperature):
    """Predict voltage and temperature from the current alone."""
    # The cell has rested, so the air is at the cell's starting temperature.
    cell = Cell(p, start_charge, start_temperature, air=start_temperature)
    result = [(cell.step(i), cell.temperature) for i in current]
    return np.array(result).T


def rms(error):
    """Root mean square error: the typical size of the error."""
    return float(np.sqrt(np.mean(np.square(error))))
