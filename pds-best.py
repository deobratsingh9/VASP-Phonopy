import yaml
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

def read_band_labels_from_conf(conf_file="band.conf"):
    try:
        with open(conf_file, "r") as f:
            for line in f:
                if line.strip().startswith("BAND_LABELS"):
                    return line.split("=")[1].strip().split()
    except FileNotFoundError:
        return []
    return []

# Load band.yaml
with open("band.yaml", "r") as f:
    data = yaml.safe_load(f)

qpoints = data["phonon"]
bands = []
projections = []
distances = [0.0]

# Compute cumulative k-path distance
prev_q = np.array(qpoints[0]["q-position"])
for q in qpoints[1:]:
    curr_q = np.array(q["q-position"])
    dist = np.linalg.norm(curr_q - prev_q)
    distances.append(distances[-1] + dist)
    prev_q = curr_q

# Extract frequencies and projections
for q in qpoints:
    freqs = []
    proj = []
    for band in q["band"]:
        freqs.append(band["frequency"])
        eigvecs = np.array(band["eigenvector"])
        proj_val = np.sum(np.abs(eigvecs[:, 2]))  # z-axis projection
        proj.append(proj_val)
    bands.append(freqs)
    projections.append(proj)

bands = np.array(bands)
projections = np.array(projections)
proj_norm = projections / projections.max()
x = np.array(distances)

# Detect segment breaks and labels
segments = []
labels = []
for i, q in enumerate(qpoints):
    if "label" in q and q["label"] != "":
        segments.append(x[i])
        labels.append(q["label"].replace("Γ", "G"))

# Fallback: read from band.conf if band.yaml lacks labels
if len(segments) == 0:
    conf_labels = read_band_labels_from_conf()
    if conf_labels:
        step = len(qpoints) // (len(conf_labels) - 1)
        segments = [x[min(i * step, len(x) - 1)] for i in range(len(conf_labels))]
        labels = [lbl.replace("Γ", "G") for lbl in conf_labels]

# Final fallback if nothing found
if len(segments) == 0:
    segments = [0.0, 0.1369, 0.2411, 0.3779, 0.4821]
    labels = ["G", "S", "Y", "X", "G"]

# Custom colormap: Red (C atoms) → Blue (P atoms)
colors = ["Red", "Blue"]
cmap = LinearSegmentedColormap.from_list("P_vs_C", colors)

# Plot
fig, ax = plt.subplots(figsize=(8, 6))
num_bands = bands.shape[1]

# Smooth lines + color scatter
for i in range(num_bands):
    ax.plot(x, bands[:, i], color="gray", linewidth=0.8)
    sc = ax.scatter(x, bands[:, i], c=proj_norm[:, i], cmap=cmap, s=15)

# Axis labels and limits
ax.set_ylabel("Frequency (THz)")
ax.set_xlabel("Wave vector")
ax.set_title("Phonon Band Dispersion with z-axis Projection")
ax.set_ylim(0, 42)  # Adjust to 60 if needed

# Apply labels and vertical lines
ax.set_xticks(segments)
ax.set_xticklabels(labels)
for pos in segments:
    ax.axvline(pos, color="gray", linestyle="--", linewidth=0.8)

# Crop x-axis to first and last segment
ax.set_xlim(segments[0], segments[-1])

# Colorbar with descriptive label
cbar = plt.colorbar(sc)
cbar.set_label("Projection intensity (Red = P atoms, Blue = C atoms)")

plt.tight_layout()
plt.savefig("projected_band.png", dpi=300)
print("Plot saved as projected_band.png")
