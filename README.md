# Predicting battery voltage and temperature for a forklift shift

This project models one lithium-ion cell in Python. It predicts the cell's voltage and temperature from the current alone. I fitted it on a pulse test and two calm drives, then tested it once on a hard drive it had never seen. I later tested the same model on five more unseen drives. After that I used it to compare two battery sizes and two ways of charging for one made-up forklift shift. The test data is public, from Phillip Kollmeyer (2018).

## Results

Error on the unseen US06 drive, from full to empty:

| | Model | Simpler model, one resistor |
|---|---|---|
| Voltage error (RMS) | 17.6 mV | 58.1 mV |
| Temperature error (RMS) | 0.39 °C | 0.72 °C |

The average voltage error is 0.39%. The hottest point was 32.9 °C and the model predicted 32.7 °C.

![Predicted and measured voltage and temperature on the US06 drive](test_predictions.png)

- The biggest voltage error is 100 mV, near the end of the drive at 7% charge.
- Above 8 A the predicted voltage is too low by 22 to 26 mV on average. The model uses the same resistance at every current and temperature, and that may be the reason.
- I also checked a full charge at a 1-hour rate, because the forklift study needs charging. The voltage error there is 36.3 mV, twice as big as on the drive, and the temperature error is 0.59 °C.

## Five more unseen drives

After the project was finished, I tested the model on five more drives from the same dataset. I didn't fit it again or change anything.

| Drive | Voltage error (RMS) | Temperature error (RMS) |
|---|---|---|
| US06, from above | 17.6 mV | 0.39 °C |
| Cycle 1 | 12.6 mV | 3.38 °C |
| Cycle 2 | 15.3 mV | 0.22 °C |
| Cycle 3 | 9.6 mV | 0.22 °C |
| Cycle 4 | 32.5 mV | 0.23 °C |
| NN | 9.1 mV | 0.20 °C |

- The voltage error is 17.6 mV or less on five of the six drives, and the temperature error is 0.39 °C or less on five of the six. The two misses are on different drives.
- Cycle 1 misses on temperature. The chamber was at 23 °C at the start and warmed up to 25 °C, but the model assumes the air stays at the cell's starting temperature, which was 21.8 °C.
- Cycle 4 misses on voltage. The error is 8.3 mV above 10% charge and 77.1 mV below it, so the model is poor when the cell is almost empty.
- Cycles 1 to 4 are random mixes of standard drives, including the two I fitted on. The tests are new to the model, but some of the driving patterns are not.

## The idea

When a cell delivers current, its voltage drops in two ways. One part of the drop appears at once. The rest builds up slowly and fades slowly after the current stops.

![Resting voltage and one current pulse](step1_pulse_test.png)

The model copies this with a small electrical circuit:

- the resting voltage, which depends only on how full the cell is
- one resistor (R0) for the drop that appears at once
- two RC pairs for the slow part, one that takes about 6 seconds and one that takes about 89 seconds

The lost voltage turns into heat. The temperature model adds up this heat and subtracts what escapes to the air. It has two numbers, the cell's heat capacity (50.6 J/K) and its cooling (0.150 W/K).

## The model

I compared three versions. Each was fitted on the pulse test and two drives (HWFET and UDDS), and I chose between them on a third drive (LA92):

| Model | Voltage error on LA92 | Temperature error on LA92 |
|---|---|---|
| One resistor | 27.9 mV | 0.34 °C |
| One resistor and 1 RC pair | 10.0 mV | 0.19 °C |
| One resistor and 2 RC pairs | 7.5 mV | 0.17 °C |

I chose two RC pairs before looking at any US06 predictions, and didn't change the model afterwards.

## One forklift shift

**The shift is made up.** The power levels, times and breaks are assumptions, and they don't come from a real truck. It is 8 hours long with 7 hours of work, one 30-minute break and two 15-minute breaks. The truck uses 27.1 kWh. Both batteries use the same 20 kW charger, and the truck stops at 10% charge.

| Battery | Charging | Result | Lowest charge | Time to full after the shift |
|---|---|---|---|---|
| 24 kWh | After the shift | Empty after 6.3 hours | 10% | 73 min |
| 24 kWh | In breaks and after | Finishes | 57% | 31 min |
| 36 kWh | After the shift | Finishes | 25% | 87 min |
| 36 kWh | In breaks and after | Finishes | 72% | 27 min |

![State of charge during the made-up shift](step4_forklift_shift.png)

- The 24 kWh battery is big enough only if it is charged in the breaks. With break charging it could handle a shift about 48% harder. The 36 kWh battery charged after the shift could handle about 18% harder.
- Break charging makes more heat. With cooling like the lab, the 24 kWh battery reaches 26.9 °C. With no cooling at all it would reach 53.1 °C. A real battery would be somewhere between, so it would need a cooling check.

## Run it

You need Python 3.9 or newer. The data is already in `battery_data.npz`.

```
pip install -r requirements.txt
python step3_final_test.py
```

- `step1_look_at_data.py` plots the resting voltage and one pulse.
- `step2_fit_model.py` fits the three versions and saves the best one to `parameters.json`.
- `step3_final_test.py` tests the model on US06 and saves every prediction to `test_predictions.csv`.
- `step4_forklift_shift.py` runs the made-up shift.
- `step5_more_tests.py` tests the same model on five more unseen drives.
- `battery_model.py` holds the model itself.
- `prepare_data.py` shows how `battery_data.npz` was made. You don't need to run it.
- `prepare_more_tests.py` shows how `more_tests.npz` was made. You don't need to run that one either.

## MATLAB version

The `matlab` folder has the same model written in MATLAB. It loads the values from `parameters.json`, so nothing is fitted again. It needs MATLAB R2019a or newer and no toolboxes.

Download the whole project, open `matlab/run_us06_test.m` and click Run. I ran it in MATLAB Online (R2026b) and got the same errors as Python on the US06 drive:

| | Python | MATLAB |
|---|---|---|
| Voltage error (RMS) | 17.62 mV | 17.62 mV |
| Temperature error (RMS) | 0.391 °C | 0.391 °C |

![Predicted and measured voltage and temperature in MATLAB](matlab/us06_matlab.png)

This shows that both versions do the same calculation. It doesn't make the model more accurate.

- `cell_model.m` holds the model.
- `run_us06_test.m` runs the US06 test, prints the errors and draws the plot.
- `us06_test.csv` is the US06 test, and `export_us06.py` shows how it was made. The data credit and license are in `matlab/DATA_LICENSE.txt`.

## Limits

- All the data comes from one cell (Panasonic NCR18650PF, 2.9 Ah). Other cells will have other numbers, and many forklifts use LFP cells, which behave differently.
- The model assumes the air stays at one temperature. Cycle 1 shows that it goes wrong when the air warms up.
- All the tests were done in a 25 °C chamber, and the cell stayed below 33 °C. The model hasn't been tested for a cold store or a hot battery, so the 53.1 °C result is a rough estimate.
- The model doesn't include ageing. It can't say how break charging changes battery life.
- The forklift battery is one cell multiplied by 2,296 or 3,444. A real battery has cells that differ, connections that add resistance, and electronics that use power.
- There is no forklift data here, so the shift results haven't been checked against a real truck.

## Data

- P. Kollmeyer, "Panasonic 18650PF Li-ion Battery Data", Mendeley Data, V1 (2018). [doi.org/10.17632/wykht8y7tg.1](https://doi.org/10.17632/wykht8y7tg.1)
- The license is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I kept eleven of the 25 °C tests and averaged them over each second. The details are in `DATA_LICENSE.txt`.
- The files came from a copy on GitHub, [fededc88/panasonic-18650pf-data](https://github.com/fededc88/panasonic-18650pf-data).
