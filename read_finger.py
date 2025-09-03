#!/usr/bin/env python3
"""
logger_raw.py
Logs raw ADC values from Arduino into a file (one value per line).
Fixed serial port and baud for simplicity.

Config:
  PORT = "/dev/ttyUSB0"
  BAUD = 115200
"""

import os
import sys
from datetime import datetime
import serial

# === CONFIG ===
PORT = "/dev/ttyUSB0"   # your Arduino port
BAUD = 115200           # must match Serial.begin() in Arduino

def main():
    # Create logs folder and filename
    os.makedirs("logs", exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = os.path.join("logs", f"raw-{ts}.csv")

    print(f"[INFO] Opening serial {PORT} @ {BAUD} ...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=1)
    except Exception as e:
        print(f"[ERR] Could not open serial: {e}")
        sys.exit(1)

    print(f"[INFO] Writing to {out_path}")
    f = open(out_path, "w")

    try:
        while True:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            if line.isdigit():   # only integers
                f.write(line + "\n")
                f.flush()
                print(line)
    except KeyboardInterrupt:
        print("\n[INFO] Stopping logging (Ctrl+C).")
    finally:
        f.close()
        ser.close()
        print(f"[INFO] Saved: {out_path}")

if __name__ == "__main__":
    main()
