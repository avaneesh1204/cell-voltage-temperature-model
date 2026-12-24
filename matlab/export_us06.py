"""Export the US06 test from battery_data.npz to us06_test.csv, for MATLAB.

You don't need to run this, because us06_test.csv is already in this folder.
Run with:  python export_us06.py
"""
from pathlib import Path

import numpy as np

folder = Path(__file__).parent
data = np.load(folder.parent / "battery_data.npz")
columns = ("current_A", "voltage_V", "temperature_C")
table = np.column_stack([data[f"us06_{name}"].astype(float) for name in columns])
seconds = np.arange(1, len(table) + 1)
np.savetxt(folder / "us06_test.csv", np.column_stack([seconds, table]), delimiter=",",
           comments="", fmt=["%d", "%.9g", "%.9g", "%.9g"],
           header="second,current_A,voltage_V,temperature_C")
