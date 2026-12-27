"""Step 5: test the same model on five more drives it has never seen.

Nothing is fitted here. The model is the one saved in parameters.json, and
US06 from step 3 is included so that all six unseen drives are in one table.

Run with:  python step5_more_tests.py
"""
import numpy as np

from battery_model import folder, load_parameters, load_test, rms, simulate

p = load_parameters()
first = np.load(folder / "battery_data.npz")
more = dict(np.load(folder / "more_tests.npz"))
more["capacity_Ah"] = first["capacity_Ah"]       # load_test needs the cell's capacity
drives = {"US06": (first, "us06"), "Cycle 1": (more, "cycle1"), "Cycle 2": (more, "cycle2"),
          "Cycle 3": (more, "cycle3"), "Cycle 4": (more, "cycle4"), "NN": (more, "nn")}

print("Drive      voltage   above 10%   below 10%   temperature")
for name, (data, key) in drives.items():
    current, voltage, temperature, charge = load_test(data, key)
    V, T = simulate(p, current, 1.0, temperature[0])
    error, above = 1000 * (V - voltage), charge > 0.1
    print(f"{name:8} {rms(error):6.1f} mV {rms(error[above]):8.1f} mV "
          f"{rms(error[~above]):8.1f} mV {rms(T - temperature):10.2f} C")
