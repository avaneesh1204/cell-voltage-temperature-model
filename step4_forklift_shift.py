"""Step 4: compare two battery sizes and two charging strategies for one shift.

THE SHIFT IS MADE UP. The power levels, times and breaks are assumptions.
They are not from any truck maker or any real truck.

Run with:  python step4_forklift_shift.py     (takes about a minute)
"""
import matplotlib.pyplot as plt
import numpy as np

from battery_model import Cell, folder, load_parameters

p = load_parameters()

# The made-up work cycle: what the truck does, seconds, power from the battery in kW.
WORK_CYCLE = [("speed up with load", 6, 9.0), ("drive with load", 34, 4.5),
              ("lift", 10, 12.0), ("lower", 10, 0.5),
              ("speed up empty", 5, 7.0), ("drive empty", 30, 3.5),
              ("brake", 5, -3.0), ("wait", 20, 0.3)]
# The made-up 8-hour shift: minutes of work and break, in turn.
SHIFT = [("work", 120), ("break", 15), ("work", 120), ("break", 30),
         ("work", 105), ("break", 15), ("work", 75)]

IN_SERIES = 14                                   # 14 cells in series is about 50 V
SIZES = {"24 kWh": 164, "36 kWh": 246}           # groups of cells in parallel
CHARGER_KW = 20
EMPTY = 0.10                                     # the truck stops at 10% charge
MAX_CELL_V = 4.2
MAX_CHARGE_A = p["capacity_Ah"]                  # never faster than a 1-hour charge

cycle = np.concatenate([np.full(seconds, kW) for _, seconds, kW in WORK_CYCLE])
plan = []
for kind, minutes in SHIFT:
    seconds = 60 * minutes
    plan.append((kind, np.resize(cycle, seconds) if kind == "work" else np.zeros(seconds)))


def cell_current(cell, watts):
    """The current that gives this power, within the charging limits."""
    resting, R0, _ = cell.look_up()
    base = resting - sum(cell.drops)
    # power = current * (base - current * R0), solved for current
    current = (base - np.sqrt(base**2 - 4 * R0 * watts)) / (2 * R0)
    if current < 0 and cell.charge >= 1:
        return 0.0                               # already full
    return max(current, -MAX_CHARGE_A, min(0, (base - MAX_CELL_V) / R0))


def run_shift(parallel, charge_in_breaks, cooling=1.0, harder=1.0):
    """Run the shift on one battery. Every cell is assumed to be identical."""
    cells = IN_SERIES * parallel
    cell = Cell(p, cooling=cooling)
    charge, temperature, voltages = [], [], []
    from_charger = 0.0
    finished = True
    for kind, kilowatts in plan:
        for kW in kilowatts * harder:
            if kind == "break" and charge_in_breaks:
                kW = -CHARGER_KW
            current = cell_current(cell, 1000 * kW / cells) if kW else 0.0
            voltages.append(cell.step(current))
            if kind == "break":
                from_charger -= current * voltages[-1] * cells / 3.6e6
            charge.append(cell.charge)
            temperature.append(cell.temperature)
            if cell.charge < EMPTY:
                finished = False
                break
        if not finished:
            break
    # Fill up after the shift.
    refill = 0
    while cell.charge < 1:
        cell.step(cell_current(cell, -1000 * CHARGER_KW / cells))
        refill += 1
    return dict(finished=finished, charge=np.array(charge), temperature=np.array(temperature),
                lowest_V=min(voltages), from_charger=from_charger, refill=refill / 60)


def margin(parallel, charge_in_breaks):
    """How much harder the shift could be before the battery runs out, in percent."""
    low, high = 0.3, 3.0
    while high - low > 0.005:
        middle = (low + high) / 2
        if run_shift(parallel, charge_in_breaks, harder=middle)["finished"]:
            low = middle
        else:
            high = middle
    return 100 * (low - 1)


if __name__ == "__main__":
    work = sum(kW.sum() for _, kW in plan) / 3600
    print(f"Made-up shift: {work:.1f} kWh in 8 hours, average {cycle.mean():.2f} kW while working\n")
    print("Battery  Charging       Result               Lowest   Charged    Full again  Room for     "
          "Hottest cell")
    print("                                             charge   in breaks  after       harder work  "
          "lab cooling / none")
    results = {}
    for size, parallel in SIZES.items():
        for in_breaks in (False, True):
            r = results[size, in_breaks] = run_shift(parallel, in_breaks)
            hot = r["hot"] = run_shift(parallel, in_breaks, cooling=0.0)
            text = ("finishes the shift" if r["finished"]
                    else f"empty after {len(r['charge']) / 3600:.1f} h")
            print(f"{size}   {'in breaks' if in_breaks else 'after shift':12}   {text:18}   "
                  f"{100 * r['charge'].min():3.0f}%     {r['from_charger']:4.1f} kWh   "
                  f"{r['refill']:3.0f} min     {margin(parallel, in_breaks):+4.0f}%        "
                  f"{r['temperature'].max():.1f} / {hot['temperature'].max():.1f} C   "
                  f"lowest {r['lowest_V']:.2f} V")

    fig, ax = plt.subplots(figsize=(8, 4.2), layout="constrained")
    hour = 0
    for i, (kind, minutes) in enumerate(SHIFT):
        if kind == "break":
            ax.axvspan(hour, hour + minutes / 60, color="0.9", lw=0,
                       label="Break" if i == 1 else None)
        hour += minutes / 60
    for (size, in_breaks), r in results.items():
        hours = np.arange(len(r["charge"])) / 3600
        ax.plot(hours, 100 * r["charge"], lw=1.8, color="#D55E00" if size == "24 kWh" else "#0072B2",
                ls="-" if in_breaks else "--",
                label=f"{size}, charged {'in breaks' if in_breaks else 'after the shift'}")
        if not r["finished"]:
            ax.plot(hours[-1], 100 * r["charge"][-1], "x", color="black", ms=8, mew=2, zorder=5)
            ax.annotate("Out of charge", (hours[-1], 100 * r["charge"][-1]), xytext=(8, 7),
                        textcoords="offset points")
    ax.axhline(100 * EMPTY, color="0.4", lw=1, ls=":")
    ax.set(xlabel="Hours into the shift", ylabel="State of charge (%)", xlim=(0, 8), ylim=(0, 104),
           title="Made-up forklift shift: two battery sizes, two ways to charge")
    ax.spines[["top", "right"]].set_visible(False)
    fig.legend(loc="outside lower center", ncols=3, frameon=False)
    fig.savefig(folder / "step4_forklift_shift.png", dpi=200)
    plt.show()
