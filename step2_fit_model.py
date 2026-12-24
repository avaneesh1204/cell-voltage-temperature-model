"""Step 2: fit the model, and choose how many RC pairs to use.

Fitted on:  the pulse test and two calm drives (HWFET and UDDS)
Chosen on:  a third drive (LA92)
US06 is the final test, so this script never uses it.

Run with:  python step2_fit_model.py     (takes about a minute)
"""
import itertools
import json

import numpy as np
from scipy.optimize import least_squares, nnls
from scipy.signal import lfilter

from battery_model import folder, load_test, rms, simulate

KNOTS = np.array([0, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0])     # charge levels with a resistance
data = np.load(folder / "battery_data.npz")
pulses = [f"pulse{i}" for i in range(1, int(data["pulse_groups"]) + 1)]
drives = ["hwfet", "udds"]
tests = {name: load_test(data, name) for name in pulses + drives}


def resting_voltage():
    """The voltage just before each pulse, when the cell has rested for a long time."""
    points = []
    for name in pulses:
        current, voltage, _, charge = tests[name]
        starts = np.where((current[1:] > 0.3) & (current[:-1] < 0.05))[0]
        points += [(charge[s - 2], voltage[s - 2]) for s in starts]
    return np.array(sorted(points)).T


ocv_charge, ocv_V = resting_voltage()


def fade(signal, tau):
    """How an RC pair with time constant tau follows a signal."""
    keep = np.exp(-1 / tau)
    return lfilter([1 - keep], [1, -keep], signal, axis=0)


def fit_resistances(taus):
    """For given time constants, find the resistances that fit the voltage best."""
    rows, drops = [], []
    for current, voltage, _, charge in tests.values():
        # Share the current between the two nearest charge levels.
        shares = np.array([np.interp(charge, KNOTS, unit) for unit in np.eye(len(KNOTS))]).T
        shared = shares * current[:, None]
        rows.append(np.hstack([shared] + [fade(shared, tau) for tau in taus]))
        drops.append(np.interp(charge, ocv_charge, ocv_V) - voltage)
    A, b = np.vstack(rows), np.concatenate(drops)
    # Non-negative least squares: a resistance can't be below zero.
    R, _ = nnls(A.T @ A, A.T @ b)
    return R.reshape(len(taus) + 1, -1), rms(A @ R - b)


def fit_thermal(p):
    """Find the heat capacity and cooling that fit the measured temperature best."""
    runs = []
    for name in drives:
        current, _, temperature, charge = tests[name]
        predicted, _ = simulate(p, current, charge[0], temperature[0])
        heat = current * (np.interp(charge, ocv_charge, ocv_V) - predicted)
        runs.append((heat, temperature))

    def error(x):
        capacity, cooling = np.exp(x)
        return np.concatenate([
            t[0] + fade(heat, capacity / cooling) / cooling - t for heat, t in runs])

    return np.exp(least_squares(error, np.log([45, 0.1])).x)


def fit(pairs):
    """Try many time constants and keep the best set."""
    choices = {0: [()],
               1: [(t,) for t in np.geomspace(3, 1000, 25)],
               2: list(itertools.product(np.geomspace(1, 30, 12), np.geomspace(35, 2000, 14)))}
    taus = min(choices[pairs], key=lambda c: fit_resistances(c)[1])
    R, error = fit_resistances(taus)
    p = {"capacity_Ah": float(data["capacity_Ah"]),
         "ocv_charge": ocv_charge.tolist(), "ocv_V": ocv_V.tolist(),
         "knots": KNOTS.tolist(), "R0_ohm": R[0].tolist(), "R_ohm": R[1:].tolist(),
         "time_constants_s": [float(t) for t in taus],
         "heat_capacity_J_per_K": 45.0, "cooling_W_per_K": 0.1}
    p["heat_capacity_J_per_K"], p["cooling_W_per_K"] = map(float, fit_thermal(p))
    return p, error


if __name__ == "__main__":
    current, voltage, temperature, charge = load_test(data, "la92")
    best = None
    print("Model             fit error   LA92 voltage error   LA92 temperature error")
    for pairs in (0, 1, 2):
        p, fit_error = fit(pairs)
        V, T = simulate(p, current, charge[0], temperature[0])
        print(f"R0 + {pairs} RC pairs  {1000 * fit_error:5.1f} mV        "
              f"{1000 * rms(V - voltage):5.1f} mV              {rms(T - temperature):.2f} C")
        if best is None or rms(V - voltage) < best[0]:
            best = rms(V - voltage), pairs, p
    _, pairs, p = best
    (folder / "parameters.json").write_text(json.dumps(p, indent=1))
    middle = KNOTS.tolist().index(0.6)
    print(f"\nChosen: R0 + {pairs} RC pairs. Saved to parameters.json.")
    print("At 60% charge: R0 =", round(1000 * p["R0_ohm"][middle], 1), "mohm, RC resistances =",
          [round(1000 * r[middle], 1) for r in p["R_ohm"]], "mohm")
    print("Time constants:", [round(t) for t in p["time_constants_s"]], "s")
    print(f"Heat capacity {p['heat_capacity_J_per_K']:.1f} J/K, "
          f"cooling {p['cooling_W_per_K']:.3f} W/K")
