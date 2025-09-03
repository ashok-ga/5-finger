#!/usr/bin/env python3
"""
live_plot.py
Reads raw ADC from serial, rejects out-of-range, normalizes with CAL_MIN/MAX,
applies arcsin linearization, and shows a LIVE plot of degrees.

Config at the top. No CLI args needed.

Requires: pyserial, matplotlib, numpy
"""

import os
import sys
import time
import math
import numpy as np
import serial
import matplotlib.pyplot as plt
from collections import deque
from datetime import datetime
from matplotlib.animation import FuncAnimation

# ====== CONFIG ======
PORT = "/dev/ttyUSB0"     # your serial port (Linux). Use "COM5" on Windows if needed.
BAUD = 115200             # must match Arduino Serial.begin()
CAL_MIN_ADC = 2255        # reject < CAL_MIN_ADC
CAL_MAX_ADC = 3583        # reject > CAL_MAX_ADC
SAMPLE_HZ = 50            # target read/plot loop speed (approx)
WINDOW_SEC = 20           # how many seconds of data to show on the live plot window
ROLLING_WIN = 5           # set >1 to apply rolling mean to degrees for smoother curve
LOG_TO_CSV = True         # toggle logging
LOG_PATH = "logs/data.csv"  # file to append degrees to (one per line) when LOG_TO_CSV=True

# ====== HELPERS ======
def asin_linearize(raw: int) -> float:
    """Reject out-of-range. Otherwise normalize raw->x in [0,1],
    map to s in [-1,1], return degrees in [0,180]. Returns math.nan if rejected."""
    if raw < CAL_MIN_ADC or raw > CAL_MAX_ADC:
        return math.nan
    span = CAL_MAX_ADC - CAL_MIN_ADC
    if span <= 0:
        return math.nan
    x = (raw - CAL_MIN_ADC) / float(span)     # [0,1]
    s = 2.0 * x - 1.0                         # [-1,1]
    deg = math.degrees(math.asin(s)) + 90.0   # [0,180]
    return deg

def rolling_mean(arr: np.ndarray, win: int) -> np.ndarray:
    if win <= 1 or len(arr) < win:
        return arr
    kernel = np.ones(win) / float(win)
    return np.convolve(arr, kernel, mode="same")

# ====== SETUP ======
os.makedirs("logs", exist_ok=True)

print(f"[INFO] Opening serial {PORT} @ {BAUD} ...")
try:
    ser = serial.Serial(PORT, BAUD, timeout=0.1)
except Exception as e:
    print(f"[ERR] Could not open serial: {e}")
    sys.exit(1)

log_f = None
if LOG_TO_CSV:
    # create/append and also start a new session marker
    new_session = not os.path.exists(LOG_PATH)
    log_f = open(LOG_PATH, "a")
    if new_session:
        print(f"[INFO] Creating {LOG_PATH}")
    log_f.write(f"# session start {datetime.now().isoformat()}\n")

# ring buffers sized to WINDOW_SEC * SAMPLE_HZ
maxlen = max(50, WINDOW_SEC * SAMPLE_HZ)
t_buf = deque(maxlen=maxlen)   # seconds since start
deg_buf = deque(maxlen=maxlen) # degrees (nan for rejected)

t0 = time.time()

# ====== MATPLOTLIB FIGURE ======
plt.figure(figsize=(9, 5))
ax = plt.gca()
line, = ax.plot([], [], lw=1.5)
ax.set_title("Live Angle (asin-linearized)")
ax.set_xlabel("Time (s)")
ax.set_ylabel("Degrees (0..180)")
ax.set_ylim(-5, 185)
ax.set_xlim(0, WINDOW_SEC)
ax.grid(True, linestyle="--", alpha=0.4)

txt_stats = ax.text(
    0.01, 0.97,
    "",
    transform=ax.transAxes,
    va="top", ha="left", fontsize=9,
    bbox=dict(boxstyle="round", alpha=0.1)
)

# ====== UPDATE LOOP ======
def read_one_value():
    """Read one raw integer from serial; return int or None."""
    try:
        line = ser.readline().decode("utf-8", errors="ignore").strip()
        if not line:
            return None
        # allow signed/unsigned
        if not all(ch.isdigit() or ch in "+-" for ch in line):
            return None
        return int(line)
    except Exception:
        return None

def animate(_frame):
    # read as fast as available for the frame interval
    # try multiple reads to catch up
    reads_per_frame = max(1, int(SAMPLE_HZ / 10))
    for _ in range(reads_per_frame):
        v = read_one_value()
        if v is None:
            break
        deg = asin_linearize(v)  # NaN if rejected

        # keep time
        t = time.time() - t0
        t_buf.append(t)
        deg_buf.append(deg)

        # log only kept values (optional: log raw instead—your call)
        if LOG_TO_CSV and log_f is not None and not math.isnan(deg):
            log_f.write(f"{deg:.3f}\n")
            log_f.flush()

    if not t_buf:
        return line,

    # prepare arrays
    t_arr = np.array(t_buf, dtype=float)
    d_arr = np.array(deg_buf, dtype=float)

    # smooth degrees (keeping NaNs)
    if ROLLING_WIN > 1:
        # replace NaNs temporarily for smoothing, then restore
        mask = np.isnan(d_arr)
        filled = np.copy(d_arr)
        if np.any(~mask):
            # forward-fill simple
            last = 0.0
            for i in range(len(filled)):
                if math.isnan(filled[i]):
                    filled[i] = last
                else:
                    last = filled[i]
            sm = rolling_mean(filled, ROLLING_WIN)
            d_arr[~mask] = sm[~mask]

    # update view window
    t_max = t_arr[-1]
    t_min = max(0.0, t_max - WINDOW_SEC)
    ax.set_xlim(t_min, t_min + WINDOW_SEC)

    # mask rejected (NaN) for plotting
    ok = ~np.isnan(d_arr)
    line.set_data(t_arr[ok], d_arr[ok])

    # quick stats over kept data in window
    kept = d_arr[ok]
    if kept.size:
        s_min = np.min(kept)
        s_max = np.max(kept)
        s_mean = np.mean(kept)
        txt_stats.set_text(f"min:{s_min:5.1f}  max:{s_max:5.1f}  mean:{s_mean:5.1f}  kept:{kept.size}")
    else:
        txt_stats.set_text("no valid samples in window")

    return line,

# run animation
ani = FuncAnimation(plt.gcf(), animate, interval=1000 // max(1, SAMPLE_HZ // 2))
print("[INFO] Live plot running. Press Ctrl+C to exit.")
try:
    plt.show()
except KeyboardInterrupt:
    pass
finally:
    if log_f:
        log_f.write(f"# session end {datetime.now().isoformat()}\n")
        log_f.close()
    ser.close()
    print("\n[INFO] Closed serial and log.")
