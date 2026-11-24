import math
import tkinter as tk
from collections import deque
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from illmato_p5 import IlMatto

UPDATE_MS = 20                      # update time constant
PLOT_MS = 100                       # plot update time constant
WINDOW_S = 10                       # window time size
HISTORY = WINDOW_S * 1000 // UPDATE_MS  # amount of things to keep
MAX_VOLTAGE = 3.3
BAUDERATE = 9600
REPLY_TIMEOUT_S = 0.05

def waveform(shape, t, frequency, amplityde, offset):

    phase = 2 * math.pi * frequency * t
    if shape =="Sine":
        value = math.sin(phase)
    else:
        value = 1 if math.sin(phase) >= 0 else -1
    return offset + amplityde * value

def clamp(volts)
    return max(0.0, min(MAX_VOLTAGE, volts))

class bridgeApp:
    def __init__(self, root):         #creates the bridge app class
        self.root = self
        #self.root.title("DAC Bridge")

        self.link = None
        self.start_time = 0.0

        #stores previous WINDOW_S amount of data to plot
        self.times = deque(maxlen=HISTORY)          
        self.targets = deque(maxlen=HISTORY)
        self.measured = deque(maxlen=HISTORY)   

        self.build_plots()
        self.build_controls()

        #self.root.after(UPDATE_MS, self.update_loop)

    def build_plots(self):
        figure = Figure(figsize= ( 7, 5), dpi = 100)
        self.target_ax = figure.add_subplot(2,1,1)          #plot for target
        self.real_ax = figure.add_subplot(2,1,1)            #plot for real

        self.target_ax.set_title("target voltage")          #confugure plots
        self.real_ax.set_title("real/measured voltage")
        self.real_ax.set_xlabel("time (seconds)")

        self.target_ax.set_ylabel("voltage (V)")
        self.target_ax.set_ylim(0, V_max + 0.2)
        self.target_ax.grid(True)
        
        self.real_ax.set_ylabel("voltage (V)")
        self.real_ax.set_ylim(0, V_max + 0.2)
        self.real_ax.grid(True)


    def build_controls(self):
        panel = ttk.Frame(self.root, padding = 10)
        panel.grid(row = 0, column= 1, sticky= "n")

        conection = ttk.Labelframe(panel, text = "conection", padding = 8)
        conection.pack(fill="x", pady = 5)

        #conection settings
        self.port_var = tk.StringVar(vallue = "temp")
        self.port_box = ttk.Combobox(conection, textvariable=self.port_var, width= 15)
        self.port_box.grid(row=0, column= 0, padx= 0)   
        ttk.Button(conection, text= "refresh", command=self.refresh_ports).grid(row=0, column= 1)
        self.connect_button = ttk.Button(conection, text="Connect", command=self.toggle_connection)
        self.connect_button.grid(row=1, column=0, columnspan= 2, sticky= "ew", pady= 4)
        self.refresh_ports()

        # sig gen settings
        sig = ttk.LabelFrame(panel, text="Signal", padding=8)
        sig.pack(fill="x", pady=5)

        ttk.Label(sig, text="Waveform").grid(row=0, column=0, sticky="w")
        self.shape_var = tk.StringVar(value="Sine")
        ttk.Combobox(sig, textvariable=self.shape_var, values=["Sine", "Square"], state="readonly", width=8).grid(row=0, column=1, pady=2)

        # Number inputs: (label, default, min, max, step)
        self.freq_var = self.add_number(sig, 1, "Frequency (Hz)", 1.0, 0.0, 10.0, 0.1)
        self.amp_var = self.add_number(sig, 2, "Amplitude (V)", 1.0, 0.0, 2.5, 0.1)
        self.offset_var = self.add_number(sig, 3, "Offset (V)", 2.5, 0.0, 5.0, 0.1)

        ttk.Button(sig, text="Send to ATmega", command=self.send_settings).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        #live read
        live = ttk.LabelFrame(panel, text="Live", padding=8)
        live.pack(fill="x", pady=5)
        self.status_var = tk.StringVar(value="Disconnected")
        self.readout_var = tk.StringVar(value="Target: -   Real: -")
        ttk.Label(live, textvariable=self.status_var).pack(anchor="w")
        ttk.Label(live, textvariable=self.readout_var).pack(anchor="w")

    def refresh_ports(self):
        print("na")

    def add_number(self):
        print("na")
    
    def send_settings(self):
        print("na")

    def toggle_connection(self):
        print("na")

if __name__ == "__main__":
    root = tk.Tk()
    bridgeApp(root)
    root.mainloop()