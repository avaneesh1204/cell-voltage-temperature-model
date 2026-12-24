"""Shrink the public test files into one small file, battery_data.npz.

You don't need to run this, because battery_data.npz is already in the project.
To run it, first download the Panasonic 18650PF data (see the README)
and then:  python prepare_data.py "path/to/Panasonic 18650PF Data"
"""
import sys
from pathlib import Path

import numpy as np
from scipy.io import loadmat

source = Path(sys.argv[1]) / "25degC"
drive, charge = source / "Drive cycles", source / "Charges and Pauses"
files = {
    "hwfet": drive / "03-20-17_05.56 25degC_HWFTa_Pan18650PF.mat",
    "udds": drive / "03-21-17_00.29 25degC_UDDS_Pan18650PF.mat",
    "la92": drive / "03-21-17_09.38 25degC_LA92_Pan18650PF.mat",
    "us06": drive / "03-20-17_01.43 25degC_US06_Pan18650PF.mat",
    "charge": charge / "03-21-17_06.44 3416_Charge3.mat",
}
pulse_file = source / "5 pulse disch" / "03-11-17_08.47 25degC_5Pulse_HPPC_Pan18650PF.mat"


def read(path):
    test = loadmat(path, squeeze_me=True)["meas"]
    columns = ("Time", "Current", "Voltage", "Battery_Temp_degC", "Ah")
    return [np.asarray(test[name].item(), dtype=float) for name in columns]


def one_second(time, values):
    """Average a signal over each second."""
    grid = np.arange(time[0], time[-1], 0.1)
    grid = grid[:len(grid) // 10 * 10]
    return np.interp(grid, time, values).reshape(-1, 10).mean(axis=1)


output = {}


def save(name, time, current, voltage, temperature, used_Ah):
    # In the original files discharge is negative. Here discharge is positive.
    output[f"{name}_current_A"] = (-one_second(time, current)).astype("float32")
    output[f"{name}_voltage_V"] = one_second(time, voltage).astype("float32")
    output[f"{name}_temperature_C"] = one_second(time, temperature).astype("float32")
    output[f"{name}_used_Ah"] = used_Ah          # charge already taken out at the start


for name, path in files.items():
    time, current, voltage, temperature, Ah = read(path)
    save(name, time, current, voltage, temperature, 0.0)

# The pulse test has 14 groups of pulses with long gaps between them.
time, current, voltage, temperature, Ah = read(pulse_file)
edges = np.r_[0, np.where(np.diff(time) > 120)[0] + 1, len(time)]
for i, (a, b) in enumerate(zip(edges[:-1], edges[1:]), start=1):
    save(f"pulse{i}", time[a:b], current[a:b], voltage[a:b], temperature[a:b], -Ah[a])
output["capacity_Ah"] = -Ah[-1]                  # everything taken out in the pulse test
output["pulse_groups"] = len(edges) - 1

np.savez_compressed(Path(__file__).parent / "battery_data.npz", **output)
