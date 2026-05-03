import numpy as np
from scipy.interpolate import interp1d
from pathlib import Path
import matplotlib.pyplot as plt

root_path = Path(__file__).parent.parent.resolve()
txt = root_path / "assets" / "curves"


def load_cleaned_file(filepath):
    # normalise decimal separator and strip semicolons from VituixCAD2 export format
    cleaned_lines = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip().replace(",", ".").replace(";", "")
            if line:
                cleaned_lines.append([float(val) for val in line.split()])
    return np.array(cleaned_lines)


def process_file(filepath):
    data = load_cleaned_file(filepath)
    x, y = data[:, 0], data[:, 1]

    target_level = -4.5 if "SSL" in filepath.name else -3.0

    # shift x so the center position (closest to target_level) lands at 0
    center_idx = np.argmin(np.abs(y - target_level))
    x_centered = x - x[center_idx]

    mask = (x_centered >= -100) & (x_centered <= 100)
    x_target = np.linspace(-100, 100, 201)
    y_interp = interp1d(x_centered[mask], y[mask], kind='cubic', fill_value='extrapolate')(x_target)

    # shift vertically so center reads exactly target_level
    zero_idx = np.argmin(np.abs(x_target))
    y_shifted = y_interp - (y_interp[zero_idx] - target_level)

    return np.round(np.clip(y_shifted, -21, 0), 1).tolist()


filenames = [
    txt / "LAWO mc².txt",
    txt / "SSL 9072J.txt",
    txt / "Stagetec Aurus.txt",
    txt / "Yamaha DM1000.txt",
]

desk_curves = {Path(f).stem: process_file(f) for f in filenames}

# plot panning curves
x_axis = np.arange(-100, 101, 1)
plt.figure(figsize=(10, 6))
for name, values in desk_curves.items():
    plt.plot(x_axis, values, label=name)

plt.xlabel("Pan position (−100 = L, 0 = C, 100 = R)")
plt.ylabel("Level [dB]")
plt.title("Panning curves — real mixing desks")
plt.yticks(np.arange(-21, 1, 3))
plt.grid(True)
plt.legend()
plt.tight_layout()
# plt.show()
