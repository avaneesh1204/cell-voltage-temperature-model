"""Step 3: the final test, on a drive the model has never seen.

The model was fixed before this script was run: R0 and two RC pairs, fitted on
the pulse test and two calm drives. US06 is a hard, fast drive.

Run with:  python step3_final_test.py
"""
import matplotlib.pyplot as plt
import numpy as np

from battery_model import folder, load_parameters, load_test, rms, simulate
from step2_fit_model import fit

data = np.load(folder / "battery_data.npz")
p = load_parameters()
one_resistor, _ = fit(0)                         # a simpler model, for comparison

current, voltage, temperature, charge = load_test(data, "us06")
V, T = simulate(p, current, 1.0, temperature[0])
V0, T0 = simulate(one_resistor, current, 1.0, temperature[0])
above = charge > 0.1

print("US06, never used for fitting       model    one resistor")
print(f"Voltage error, whole drive        {1000 * rms(V - voltage):5.1f} mV  "
      f"{1000 * rms(V0 - voltage):5.1f} mV")
print(f"Voltage error, above 10% charge   {1000 * rms((V - voltage)[above]):5.1f} mV  "
      f"{1000 * rms((V0 - voltage)[above]):5.1f} mV")
print(f"Voltage error, below 10% charge   {1000 * rms((V - voltage)[~above]):5.1f} mV  "
      f"{1000 * rms((V0 - voltage)[~above]):5.1f} mV")
print(f"Average voltage error in percent  {100 * np.mean(np.abs(V - voltage) / voltage):5.2f}%")
worst = np.argmax(np.abs(V - voltage))
print(f"Biggest voltage error             {1000 * (V - voltage)[worst]:+5.0f} mV, "
      f"at {100 * charge[worst]:.0f}% charge")
print(f"Temperature error                 {rms(T - temperature):5.2f} C   {rms(T0 - temperature):5.2f} C")
print(f"Temperature error if it never changed  {rms(temperature[0] - temperature):.2f} C")
print(f"Hottest point: measured {temperature.max():.1f} C, predicted {T.max():.1f} C")

# A second check, because the forklift study also needs charging.
c_current, c_voltage, c_temperature, _ = load_test(data, "charge")
start = 1 + c_current.sum() / 3600 / p["capacity_Ah"]      # the charge ends at 100%
Vc, Tc = simulate(p, c_current, start, c_temperature[0])
print(f"\n1-hour-rate charge, also unseen: voltage error {1000 * rms(Vc - c_voltage):.1f} mV, "
      f"temperature error {rms(Tc - c_temperature):.2f} C")

# Save every prediction, so anyone can check the numbers.
table = np.column_stack([np.arange(1, len(V) + 1), current, voltage, V, temperature, T])
np.savetxt(folder / "test_predictions.csv", table, delimiter=",", comments="",
           fmt=["%d", "%.3f", "%.4f", "%.4f", "%.2f", "%.2f"],
           header="second,current_A,real_voltage_V,predicted_voltage_V,"
                  "real_temperature_C,predicted_temperature_C")

# Plot prediction and measurement.
minutes = np.arange(len(V)) / 60
measured = dict(color="#0072B2", lw=1.2, label="Measured")
predicted = dict(color="#D55E00", lw=1.2, ls=(0, (4, 1.5)), label="Predicted")
fig, axes = plt.subplots(3, 1, figsize=(7, 7.5), layout="constrained")
zoom = slice(1200, 1500)
axes[0].plot(minutes[zoom], voltage[zoom], **measured)
axes[0].plot(minutes[zoom], V[zoom], **predicted)
axes[0].set(ylabel="Voltage (V)", title="Voltage, five minutes of the US06 test")
axes[1].axhline(0, color="0.6", lw=0.8)
axes[1].plot(minutes, 1000 * (V - voltage), color="black", lw=0.6)
axes[1].set(ylabel="Voltage error (mV)", title="Predicted minus measured voltage, whole test")
axes[2].plot(minutes, temperature, **measured)
axes[2].plot(minutes, T, **predicted)
axes[2].set(ylabel="Cell temperature (°C)", xlabel="Time (minutes)", title="Cell temperature, whole test")
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
fig.legend(*axes[2].get_legend_handles_labels(), loc="outside upper right", ncols=2, frameon=False)
fig.savefig(folder / "test_predictions.png", dpi=200)
if __name__ == "__main__":
    plt.show()
