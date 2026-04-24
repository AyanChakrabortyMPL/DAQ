import matplotlib.pyplot as plt
import time
import threading
import csv
import os
from labjack import ljm


class LabJackPressureReader:
    def __init__(self, device_type="ANY", connection_type="ANY", identifier="ANY"):
        self.handle = ljm.openS(device_type, connection_type, identifier)
        info = ljm.getHandleInfo(self.handle)
        print(f"Connected to LabJack: {info}")

        self.logging = False
        self.log_thread = None

        self.time_data = []
        self.pressure_data = []

        # Plot objects
        self.fig = None
        self.ax = None
        self.line = None

    def close(self):
        self.stop_logging()
        ljm.close(self.handle)

    def read_pressure(self,
                      ain,
                      sensor_name="Pressure Sensor",
                      mode="voltage",
                      v_min=0.0,
                      v_max=5.0,
                      p_min=0.0,
                      p_max=100.0,
                      shunt_ohms=100.0,
                      save_csv=True):

        voltage = ljm.eReadName(self.handle, ain)

        if mode == "current":
            current_amps = voltage / shunt_ohms
            pressure = ((current_amps - 0.004) / (0.020 - 0.004)) * (p_max - p_min) + p_min

        elif mode == "voltage":
            pressure = ((voltage - v_min) / (v_max - v_min)) * (p_max - p_min) + p_min

        else:
            raise ValueError("mode must be 'voltage' or 'current'")

        timestamp = time.time()

        print(f"[{sensor_name}] {pressure:.2f}")

        # Save CSV per sensor
        if save_csv:
            filename = f"{sensor_name.replace(' ', '_')}.csv"
            file_exists = os.path.isfile(filename)

            with open(filename, 'a', newline='') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["Time", "Voltage", "Pressure"])
                writer.writerow([timestamp, voltage, pressure])

        return timestamp, pressure

    # -------------------------
    # LIVE PLOTTING SETUP
    # -------------------------
    def _init_plot(self, sensor_name):
        plt.ion()  # interactive mode ON

        self.fig, self.ax = plt.subplots()
        self.line, = self.ax.plot([], [])

        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Pressure")
        self.ax.set_title(sensor_name)

    def _update_plot(self):
        self.line.set_xdata(self.time_data)
        self.line.set_ydata(self.pressure_data)

        self.ax.relim()
        self.ax.autoscale_view()

        self.fig.canvas.draw()
        self.fig.canvas.flush_events()

    # -------------------------
    # LOGGING WITH LIVE PLOT
    # -------------------------
    def start_logging(self,
                      ain,
                      sensor_name="Pressure Sensor",
                      mode="voltage",
                      v_min=0.0,
                      v_max=5.0,
                      p_min=0.0,
                      p_max=100.0,
                      shunt_ohms=100.0,
                      interval=0.05,
                      live_plot=True):

        if self.logging:
            print("Already logging!")
            return

        self.logging = True
        self.time_data = []
        self.pressure_data = []

        if live_plot:
            self._init_plot(sensor_name)

        def loop():
            start_time = time.time()

            while self.logging:
                t, p = self.read_pressure(
                    ain,
                    sensor_name,
                    mode,
                    v_min,
                    v_max,
                    p_min,
                    p_max,
                    shunt_ohms
                )

                self.time_data.append(t - start_time)
                self.pressure_data.append(p)

                if live_plot:
                    self._update_plot()

                time.sleep(interval)

        self.log_thread = threading.Thread(target=loop)
        self.log_thread.start()
        print("Logging + live plot started.")

    def stop_logging(self):
        if not self.logging:
            return

        self.logging = False
        self.log_thread.join()
        print("Logging stopped.")

        plt.ioff()
        plt.show()



# -------------------------
# I lowk like dih and this is gay, but this is how you use it 
# -------------------------


lj = LabJackPressureReader()

try:
    lj.start_logging(
        "AIN0",
        sensor_name="Tank Pressure",
        mode="voltage",
        v_min=0.5,
        v_max=4.5,
        p_min=0,
        p_max=300,
        interval=0.02,
        live_plot=True   # 🔥 THIS is the key
    )

    time.sleep(10)

finally:
    lj.stop_logging()
    lj.close()