# Graph Handler
# Gallowsky 272 920 4
# Gruppe 2
# 28.06.2025

# this code is 1:1 chatGPT
# I had to correct for imprecise graph readouts by normalising the curves
# at their center positions. Smoothing was difficult and mostly created overshoot. But for a good estimation the unsmoothed cuves work well enough.

import numpy as np
from scipy.interpolate import interp1d
from pathlib import Path
from scipy.signal import savgol_filter
import matplotlib.pyplot as plt

# Path manager
root_path = Path(__file__).parent.parent.parent.resolve()

# file path
file_path = root_path / "assets" / "gallowsky"
txt = file_path / "curves"

# Tabellendatei vorbereiten (Komma zu Punkt, Semikolon entfernen)
def load_cleaned_file(filepath):
    cleaned_lines = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip().replace(",", ".").replace(";", "")
            if line:  # leere Zeilen überspringen
                cleaned_lines.append([float(val) for val in line.split()])
    return np.array(cleaned_lines)

def process_file(filepath):
    data = load_cleaned_file(filepath)
    x = data[:, 0]
    y = data[:, 1]

    # Zielpegel
    target_level = -4.5 if "SSL" in filepath.name else -3.0

    # Horizontale Zentrierung: finde Index mit Pegel nahe Ziel und verschiebe x-Achse
    center_idx = np.argmin(np.abs(y - target_level))
    center_pan = x[center_idx]
    x_centered = x - center_pan

    # Bereich auf ±100 begrenzen
    mask = (x_centered >= -100) & (x_centered <= 100)
    x_cut = x_centered[mask]
    y_cut = y[mask]

    # Interpolation auf 201 Werte von -100 bis 100
    x_target = np.linspace(-100, 100, 201)
    interpolator = interp1d(x_cut, y_cut, kind='cubic', fill_value='extrapolate')
    y_interp = interpolator(x_target)

    # Index für x=0 in x_target finden
    zero_idx = np.argmin(np.abs(x_target - 0))

    # Aktueller Pegel an Center Position
    center_value = y_interp[zero_idx]

    # Vertikale Verschiebung: Kurve so verschieben, dass y_interp[zero_idx] == target_level
    y_shifted = y_interp - (center_value - target_level)

    # Begrenzung auf -21 bis 0 dB
    y_clipped = np.clip(y_shifted, -21, 0)
    y_final = np.round(y_clipped, 1)

    return y_final.tolist()

# Dateien und Kurven verarbeiten
filenames = [
    txt / "LAWO mc².txt",
    txt / "SSL 9072J.txt",
    txt / "Stagetec Aurus.txt",
    txt / "Yamaha DM1000.txt"
]

desk_curves = {}

for fname in filenames:
    name = Path(fname).stem
    desk_curves[name] = process_file(fname)

# Visualisierung
x_axis = np.arange(-100, 101, 1)
plt.figure(figsize=(10, 6))
for name, values in desk_curves.items():
    plt.plot(x_axis, values, label=name)

plt.xlabel("Panorama-Position (-100 = Links, 0 = Center, 100 = Rechts)")
plt.ylabel("Pegel [dB]")
plt.title("Panning-Kurven verschiedener Mischpulte")
plt.grid(True)

# y-Achse mit 3 dB Schritten von -21 bis 0
yticks = np.arange(-21, 1, 3)  # 1, weil Endwert inklusiv sein soll
plt.yticks(yticks)

plt.legend()
plt.tight_layout()
plt.savefig(txt / "desk_curves.png", dpi=300)
#plt.show()

# Optional: Export
# import json
# with open(txt / "desk_curves.json", "w") as f:
     # json.dump(desk_curves, f, indent=2)
