import serial, time
from collections import deque
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button, Slider

PORT = "COM4"
BAUD = 115200

# --- Mode configurations ---
MODES = {
    "silicone": {
        "coords": np.array([[0, 0], [20, 0], [0, 20], [20, 20]], dtype=float),  # S1=BL, S2=BR, S3=TL, S4=TR
        "counts_per_gram": 0.45,
        "deadzone": 18.0,
    },
    "sponge": {
        "coords": np.array([[0, 0], [0, 20], [20, 20], [20, 0]], dtype=float),  # S1=BL, S2=TL, S3=TR, S4=BR
        "counts_per_gram": 3.69,
        "deadzone": 15.0,
    },
}

state = {
    "mode": "silicone",
    "baseline": None,
    "deadzone": MODES["silicone"]["deadzone"],
    "gain": 1.0,
}

recent = deque(maxlen=20)

ser = serial.Serial(PORT, BAUD, timeout=0.5)
time.sleep(1.5)
ser.reset_input_buffer()

print("Calibrating initial zero... DO NOT TOUCH PAD!")
while len(recent) < 20:
    line = ser.readline().decode("utf-8", errors="ignore").strip()
    parts = line.split(",")
    if len(parts) == 4 and all(p.isdigit() for p in parts):
        recent.append([int(p) for p in parts])
state["baseline"] = np.mean(recent, axis=0)
print("Ready! Opening 3D visualizer...")

# Colormap: White (0g) -> Green -> Yellow -> Red -> Dark Red/Black (500g MAX)
cmap = LinearSegmentedColormap.from_list(
    "tactile",
    [(0.0, "#ffffff"), (0.12, "#a8e6a3"), (0.25, "#2ecc71"),
     (0.50, "#f1c40f"), (0.75, "#e74c3c"), (0.90, "#7b0000"), (1.0, "#111111")]
)

X, Y = np.meshgrid(np.linspace(0, 20, 35), np.linspace(0, 20, 35))

fig = plt.figure(figsize=(9, 7))
plt.subplots_adjust(bottom=0.24)
ax = fig.add_subplot(111, projection="3d")

sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(vmin=0, vmax=500))
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, shrink=0.65, pad=0.1)
cbar.set_label("Estimated Load (g)  [500g = MAX]")

# --- Bottom GUI Controls ---
ax_zero = plt.axes([0.10, 0.11, 0.18, 0.06])
ax_mode = plt.axes([0.30, 0.11, 0.22, 0.06])
ax_dz   = plt.axes([0.62, 0.13, 0.28, 0.03])
ax_gain = plt.axes([0.62, 0.07, 0.28, 0.03])

btn_zero = Button(ax_zero, "Zero / Tare", color="#e0f7fa", hovercolor="#b2ebf2")
btn_mode = Button(ax_mode, "Mode: SILICONE", color="#fff3e0", hovercolor="#ffe0b2")
sld_dz   = Slider(ax_dz, "Deadzone", 0.0, 100.0, valinit=state["deadzone"], valstep=1.0)
sld_gain = Slider(ax_gain, "Gain", 0.2, 3.0, valinit=1.0, valstep=0.05)

def on_zero(event=None):
    if len(recent) > 0:
        state["baseline"] = np.mean(recent, axis=0)
        print(f"Re-zeroed baseline: {np.round(state['baseline'], 1)}")

def on_mode(event=None):
    state["mode"] = "sponge" if state["mode"] == "silicone" else "silicone"
    btn_mode.label.set_text(f"Mode: {state['mode'].upper()}")
    sld_dz.set_val(MODES[state["mode"]]["deadzone"])
    on_zero()

def on_dz(val):
    state["deadzone"] = val

def on_gain(val):
    state["gain"] = val

btn_zero.on_clicked(on_zero)
btn_mode.on_clicked(on_mode)
sld_dz.on_changed(on_dz)
sld_gain.on_changed(on_gain)

def read_latest():
    raw_line = None
    while ser.in_waiting:
        raw_line = ser.readline()
    if raw_line is None:
        raw_line = ser.readline()
    parts = raw_line.decode("utf-8", errors="ignore").strip().split(",")
    if len(parts) == 4 and all(p.isdigit() for p in parts):
        vals = np.array([int(p) for p in parts], dtype=float)
        recent.append(vals)
        return vals
    return None

def update(_):
    vals = read_latest()
    if vals is None:
        return

    cfg = MODES[state["mode"]]
    base = state["baseline"]

    if state["mode"] == "sponge":
        deltas = np.maximum(0.0, base - vals)
    else:
        deltas = np.abs(vals - base)

    total = np.sum(deltas)
    if total < state["deadzone"]:
        Z_new = np.zeros_like(X)
        title = f"{state['mode'].upper()} MODE | Load: 0 g | Contact: None"
    else:
        grams = (total / cfg["counts_per_gram"]) * state["gain"]
        g_clamped = min(grams, 500.0)
        cx = np.sum(deltas * cfg["coords"][:, 0]) / total
        cy = np.sum(deltas * cfg["coords"][:, 1]) / total
        depth = -(g_clamped / 500.0) * 5.0
        Z_new = depth * np.exp(-((X - cx)**2 + (Y - cy)**2) / (2 * 4.5**2))
        status = "MAX (500g+)" if grams >= 500 else f"{grams:.0f} g"
        title = f"{state['mode'].upper()} MODE | Load: {status} | Contact: ({cx:.1f}, {cy:.1f}) mm"

    ax.clear()
    ax.plot_surface(
        X, Y, Z_new,
        facecolors=cmap(np.clip(-Z_new / 5.0, 0, 1)),
        rstride=1, cstride=1, linewidth=0.2, edgecolor="#cccccc", shade=False
    )
    ax.set_xlim(0, 20); ax.set_ylim(0, 20); ax.set_zlim(-5.5, 1.0)
    ax.set_xlabel("X (mm)"); ax.set_ylabel("Y (mm)"); ax.set_zlabel("Deformation (mm)")
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.text(0, 20, 0.3, "TL", fontweight="bold")
    ax.text(20, 20, 0.3, "TR", fontweight="bold")
    ax.text(0, 0, 0.3, "BL", fontweight="bold")
    ax.text(20, 0, 0.3, "BR", fontweight="bold")

ani = FuncAnimation(fig, update, interval=40, cache_frame_data=False)
plt.show()
ser.close()
