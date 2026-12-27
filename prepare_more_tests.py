"""Shrink five more public test files into one small file, more_tests.npz.

You don't need to run this, because more_tests.npz is already in the project.
To run it, first download the Panasonic 18650PF data (see the README)
and then:  python prepare_more_tests.py "path/to/Panasonic 18650PF Data"
"""
import sys
from pathlib import Path

import numpy as np
from scipy.io import loadmat

drive = Path(sys.argv[1]) / "25degC" / "Drive cycles"
files = {
    "cycle1": "03-18-17_02.17 25degC_Cycle_1_Pan18650PF.mat",
    "cycle2": "03-19-17_03.25 25degC_Cycle_2_Pan18650PF.mat",
    "cycle3": "03-19-17_09.07 25degC_Cycle_3_Pan18650PF.mat",
    "cycle4": "03-19-17_14.31 25degC_Cycle_4_Pan18650PF.mat",
    "nn": "03-21-17_16.27 25degC_NN_Pan18650PF.mat",
}


def one_second(time, values):
    """Average a signal over each second."""
    grid = np.arange(time[0], time[-1], 0.1)
    grid = grid[:len(grid) // 10 * 10]
    return np.interp(grid, time, values).reshape(-1, 10).mean(axis=1)


output = {}
for name, file in files.items():
    test = loadmat(drive / file, squeeze_me=True)["meas"]
    time, current, voltage, temperature = (
        np.asarray(test[column].item(), dtype=float)
        for column in ("Time", "Current", "Voltage", "Battery_Temp_degC"))
    # In the original files discharge is negative. Here discharge is positive.
    output[f"{name}_current_A"] = (-one_second(time, current)).astype("float32")
    output[f"{name}_voltage_V"] = one_second(time, voltage).astype("float32")
    output[f"{name}_temperature_C"] = one_second(time, temperature).astype("float32")
    output[f"{name}_used_Ah"] = 0.0              # every drive starts from a full cell

np.savez_compressed(Path(__file__).parent / "more_tests.npz", **output)
