% RUN_US06_TEST  Test the model on the US06 drive and compare it with Python.
%
%   Open this file in MATLAB and click Run. It needs no toolboxes.
%   The parameters come from parameters.json. Nothing is fitted here.

clear
folder = fileparts(mfilename('fullpath'));
addpath(folder)
project = fileparts(folder);

% Load the parameters that Python fitted.
p = jsondecode(fileread(fullfile(project, 'parameters.json')));

% Load the US06 test. The columns are second, current, voltage and temperature.
test = readmatrix(fullfile(folder, 'us06_test.csv'));
current = test(:, 2);
real_voltage = test(:, 3);
real_temperature = test(:, 4);

% Predict. The cell starts full, at the first measured temperature.
[voltage, temperature] = cell_model(p, current, 1.0, real_temperature(1));

% RMS error: the typical size of the error.
rms_of = @(difference) sqrt(mean(difference .^ 2));

% The predictions that Python saved, to compare with.
python = readmatrix(fullfile(project, 'test_predictions.csv'));
python_voltage = python(:, 4);
python_temperature = python(:, 6);

fprintf('US06 error (RMS)    MATLAB      Python\n')
fprintf('Voltage           %6.2f mV   %6.2f mV\n', ...
    1000 * rms_of(voltage - real_voltage), 1000 * rms_of(python_voltage - real_voltage))
fprintf('Temperature       %6.3f C    %6.3f C\n', ...
    rms_of(temperature - real_temperature), rms_of(python_temperature - real_temperature))
fprintf('Hottest point: measured %.1f C, predicted %.1f C\n', ...
    max(real_temperature), max(temperature))

% Python saved 4 decimals for voltage and 2 for temperature, so differences
% up to 0.05 mV and 0.005 C are only rounding.
fprintf('Biggest difference between MATLAB and Python: %.3f mV and %.4f C\n', ...
    1000 * max(abs(voltage - python_voltage)), max(abs(temperature - python_temperature)))

% Plot the prediction and the measurement.
minutes = (0:numel(current) - 1)' / 60;
blue = [0 0.447 0.698];
orange = [0.835 0.369 0];
fig = figure('Color', 'w', 'Position', [100 100 800 650]);

subplot(2, 1, 1)
part = 1201:1500;                       % five minutes, so the lines can be seen
plot(minutes(part), real_voltage(part), '-', 'Color', blue, 'LineWidth', 1.2)
hold on
plot(minutes(part), voltage(part), '--', 'Color', orange, 'LineWidth', 1.2)
xlabel('Time (minutes)')
ylabel('Voltage (V)')
title('Voltage, five minutes of the US06 test (MATLAB)')
legend('Measured', 'Predicted', 'Location', 'northeast')
box off

subplot(2, 1, 2)
plot(minutes, real_temperature, '-', 'Color', blue, 'LineWidth', 1.2)
hold on
plot(minutes, temperature, '--', 'Color', orange, 'LineWidth', 1.2)
xlim([0 81])
title('Cell temperature, whole US06 test (MATLAB)')
xlabel('Time (minutes)')
ylabel('Cell temperature ({\circ}C)')
legend('Measured', 'Predicted', 'Location', 'northwest')
box off

print(fig, fullfile(folder, 'us06_matlab.png'), '-dpng', '-r200')
