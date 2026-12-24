function [voltage, temperature] = cell_model(p, current, start_charge, start_temperature)
% CELL_MODEL  Predict a cell's voltage and temperature from the current alone.
%
%   Voltage:      V = resting voltage - I*R0 - V1 - V2
%       R0        voltage drop that appears at once
%       V1, V2    voltage drops that build up and fade slowly (the two RC pairs)
%   Temperature:  heat stored = heat made - heat lost to the air
%
%   Current is positive when the cell is discharging. Every time step is 1 second.
%   This is the same model as Cell.step in battery_model.py.

n = numel(current);
voltage = zeros(n, 1);
temperature = zeros(n, 1);

% Where the cell starts. It has rested, so the air is at the cell's temperature.
charge = start_charge;
T = start_temperature;
air = start_temperature;
V1 = 0;
V2 = 0;

% How much of each slow drop is left after one second.
keep1 = exp(-1 / p.time_constants_s(1));
keep2 = exp(-1 / p.time_constants_s(2));

for k = 1:n
    I = current(k);

    % 1. Count the charge that left the cell in this second.
    charge = charge - I / 3600 / p.capacity_Ah;

    % 2. Look up the resting voltage and the resistances at this charge.
    resting = look_up(p.ocv_charge, p.ocv_V, charge);
    R0 = look_up(p.knots, p.R0_ohm, charge);
    R1 = look_up(p.knots, p.R_ohm(1, :), charge);
    R2 = look_up(p.knots, p.R_ohm(2, :), charge);

    % 3. Move the two RC pairs forward by one second.
    V1 = keep1 * V1 + (1 - keep1) * I * R1;
    V2 = keep2 * V2 + (1 - keep2) * I * R2;

    % 4. Voltage.
    voltage(k) = resting - I * R0 - V1 - V2;

    % 5. The lost voltage becomes heat, and some heat escapes to the air (watts).
    heat = I * (resting - voltage(k));
    lost = p.cooling_W_per_K * (T - air);
    T = T + (heat - lost) / p.heat_capacity_J_per_K;
    temperature(k) = T;
end
end


function y = look_up(x_points, y_points, x)
% Read a value between two points. Outside the points, use the nearest end.
x = min(max(x, x_points(1)), x_points(end));
y = interp1(x_points, y_points, x);
end
