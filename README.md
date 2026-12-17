# Magnetic Tactile Sensing Array

A benchtop tactile sensing pad using four linear 49E Hall-effect sensors, compliant magnetic substrates, ESP32 sampling and live Python 3D visualization. It compares silicone and sponge as candidate materials for contact sensing in robot grippers.

## Design

A contact displaces magnets embedded above a 2×2 Hall sensor array. The ESP32 samples the four channels in order on GPIO 34, 35, 32 and 33; each transmitted value averages 32 ADC reads. The host visualizer tares baselines, computes a weighted contact centroid and displays relative indentation. It includes material mode, gain and deadzone controls.

## Repository map

```text
firmware/
  tactile-stream/tactile-stream.ino   Live 4-channel CSV
  tactile-logger/tactile-logger.ino   Labeled trial capture
software/
  tactile.py                         Live 3D contact visualization
  requirements.txt                   Python dependencies
docs/
  tactile-sensing-technical-report.pdf
```

## Signal path and wiring

```text
Normal contact → pad deformation → magnet displacement
  → four Hall sensor voltages → ESP32 ADC → USB serial
  → tare / per-mode channel mapping → centroid and indentation display
```

| Acquisition column | ESP32 GPIO |
| --- | ---: |
| S1 | 34 |
| S2 | 35 |
| S3 | 32 |
| S4 | 33 |

The sketches configure 12-bit readings and 11 dB attenuation. The software mapping is substrate-specific because the physical channel layout differs between pads. The live display visualizes relative deformation rather than a calibrated force field; tare before a new trial.

## Reproduce the workflow

1. Use the appropriate ESP32 board target in Arduino IDE. Flash `firmware/tactile-stream/tactile-stream.ino` for live 4-value CSV at 115200 baud, or `firmware/tactile-logger/tactile-logger.ino` for labeled trials. The logger captures 150 frames per label, each containing label, milliseconds, and four ADC values; it prints `READY` and `DONE` markers.
2. Install the host packages with `python -m pip install -r software/requirements.txt`. Update `PORT` in `software/tactile.py` to match your board. Close Serial Monitor before launching `python software/tactile.py`.
3. Select your pad mode, tare with the pad unloaded, and check the channel mapping before comparing different assemblies.

## Measured results and limitations

- Sponge was more responsive to light loads; silicone showed greater baseline stability in the reported bench trials.
- Example sponge readings: 142 ADC counts at 60 g and 865 at 250 g. These are observations from this setup, not a fitted calibration curve or a conversion from counts to force.
- The unmounted silicone pad shifted during the 500 g trial. The result motivates a retaining fixture before heavier-load comparisons.
- Output is relative indentation and estimated contact location. A calibrated load cell, repeatable fixturing and held-out contact tests are still needed for force/localization accuracy claims.

[Download the original technical report](docs/tactile-sensing-technical-report.pdf).
