"""Step 1: look at the pulse test to see what the model has to copy.

Run with:  python step1_look_at_data.py
"""
import matplotlib.pyplot as plt
import numpy as np

from battery_model import folder, load_test
from step2_fit_model import ocv_charge, ocv_V

data = np.load(folder / "battery_data.npz")
current, voltage, temperature, charge = load_test(data, "pulse6")     # close to 60% charge
start = np.where((current[1:] > 5) & (current[:-1] < 0.05))[0][0]     # the 5.8 A pulse
part = slice(start - 20, start + 240)
seconds = np.arange(-20, 240)

fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.8), layout="constrained")
left.plot(100 * ocv_charge, ocv_V, "o-", color="#0072B2", ms=3.5, lw=1)
left.set(xlabel="State of charge (%)", ylabel="Resting voltage (V)",
         title="Resting voltage falls as the cell empties")
right.plot(seconds, voltage[part], color="#0072B2", lw=1.5)
right.axvspan(0, 10, color="0.9", lw=0)
right.set(xlabel="Time since the pulse started (s)", ylabel="Voltage (V)",
          title="One 10-second pulse at 5.8 A")
low, high = voltage[part].min(), voltage[part].max()
right.text(18, low + 0.12 * (high - low), "Jump at once: R0", va="center")
right.text(60, low + 0.62 * (high - low), "Slow recovery: RC pairs", va="center")
for ax in (left, right):
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig(folder / "step1_pulse_test.png", dpi=200)
if __name__ == "__main__":
    plt.show()
