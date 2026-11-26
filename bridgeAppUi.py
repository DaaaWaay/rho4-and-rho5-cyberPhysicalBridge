import math
import time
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
BAUDE_RATE = 9600
REPLY_TIMEOUT_S = 0.05

def waveform(shape, t, frequency, amplityde, offset):

    phase = 2 * math.pi * frequency * t
    if shape =="Sine":
        value = math.sin(phase)
    else:
        value = 1 if math.sin(phase) >= 0 else -1
    return offset + amplityde * value

def clamp(volts):
    return max(0.0, min(MAX_VOLTAGE, volts))

class bridgeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DAC Bridge")

        self.link = None
        self.start_time = 0.0

        self.board = IlMatto(baudrate=BAUDE_RATE, timeout=REPLY_TIMEOUT_S, max_voltage=MAX_VOLTAGE)
        self.start_time = 0.0
        #stores previous WINDOW_S amount of data to plot
        self.times = deque(maxlen=HISTORY)          
        self.targets = deque(maxlen=HISTORY)
        self.measured = deque(maxlen=HISTORY)   

        self.build_plots()
        self.build_controls()

        self.root.after(PLOT_MS, self.plot_loop)

    def build_plots(self):
        figure = Figure(figsize= ( 7, 5), dpi = 100)
        self.target_ax = figure.add_subplot(2,1,1)          #plot for target
        self.real_ax = figure.add_subplot(2,1,2)            #plot for real

        self.target_ax.set_title("target voltage")          #confugure plots
        self.real_ax.set_title("real/measured voltage")
        self.real_ax.set_xlabel("time (seconds)")

        self.target_ax.set_ylabel("voltage (V)")
        self.target_ax.set_ylim(0, MAX_VOLTAGE + 0.2)
        self.target_ax.grid(True)
        
        self.real_ax.set_ylabel("voltage (V)")
        self.real_ax.set_ylim(0, MAX_VOLTAGE + 0.2)
        self.real_ax.grid(True)

        self.target_line, = self.target_ax.plot([], [], color="tab:blue")
        self.real_line, = self.real_ax.plot([], [], color="tab:orange")
        figure.tight_layout()

        self.canvas = FigureCanvasTkAgg(figure, master=self.root)
        self.canvas.get_tk_widget().grid(row=0, column=0)

    def build_controls(self):
        panel = ttk.Frame(self.root, padding = 10)
        panel.grid(row = 0, column= 1, sticky= "n")

        conection = ttk.Labelframe(panel, text = "conection", padding = 8)
        conection.pack(fill="x", pady = 5)

        #conection settings
        self.port_var = tk.StringVar(value = "temp")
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
        self.error_var = tk.StringVar(value="")
        ttk.Label(live, textvariable=self.status_var).pack(anchor="w")
        ttk.Label(live, textvariable=self.readout_var).pack(anchor="w")

    #button functions
    def refresh_ports(self):
        ports = self.board.list_ports()
        self.port_box["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])      # pre-select the first port

    def add_number(self, parent, row, label, default, lo, hi, step):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w")
        var = tk.DoubleVar(value=default)
        ttk.Spinbox(parent, textvariable=var, from_=lo, to=hi, increment=step, width=8).grid(row=row, column=1, pady=2)
        return var
    
    def send_settings(self):
        if not self.board.is_connected():
            messagebox.showerror("Not connected", "Connect to the board first")
            return

        # save the settings, then keep sending the waveform to the board
        self.settings = (
            self.shape_var.get(),
            self.read_number(self.freq_var),
            self.read_number(self.amp_var),
            self.read_number(self.offset_var),
        )
        if not getattr(self, "sending", False):
            self.sending = True
            self.send_loop()

    def send_loop(self):
        if not self.board.is_connected():
            self.sending = False
            return

        t = time.time() - self.start_time
        shape, freq, amp, offset = self.settings
        target = clamp(waveform(shape, t, freq, amp, offset))
        self.board.set_voltage(target)
        # read everything the board has sent and keep the newest reading
        real = float("nan")
        while self.board.ser.in_waiting:
            volts = self.board.read_voltage()
            if not isinstance(volts, str):
                real = volts

        self.times.append(t)
        self.targets.append(target)
        self.measured.append(real)
        self.readout_var.set(f"Target: {target:.2f} V   Real: {real:.2f} V")

        self.root.after(UPDATE_MS, self.send_loop) 

    def toggle_connection(self):
        if self.board.is_connected():
            self.disconnect()
        else:
            self.connect()

    def connect(self):
        result = self.board.connect(self.port_var.get())
        if result is not True:
            messagebox.showerror("Connection failed", result)
            return

        self.board.clear_buffer()

        self.start_time = time.time()
        self.times.clear()
        self.targets.clear()
        self.measured.clear()
        self.error_var.set("")
        self.status_var.set(f"Connected to {self.port_var.get()}")
        self.connect_button.config(text="Disconnect")

    def disconnect(self):
        self.board.set_voltage(0.0)
        self.board.disconnect()
        self.status_var.set("Disconnected")
        self.connect_button.config(text="Connect")


    #loop functions

    def read_number(self, var):
        try:
            return float(var.get())
        except ValueError:
            return 0.0

    def plot_loop(self):
        if self.times:
            self.target_line.set_data(self.times, self.targets)
            self.real_line.set_data(self.times, self.measured)

            newest = self.times[-1]
            self.target_ax.set_xlim(max(0, newest - WINDOW_S), max(WINDOW_S, newest))
            self.real_ax.set_xlim(max(0, newest - WINDOW_S), max(WINDOW_S, newest))
            self.canvas.draw_idle()

        self.root.after(PLOT_MS, self.plot_loop)


if __name__ == "__main__":
    root = tk.Tk()
    bridgeApp(root)
    root.mainloop()


#im not sure what the 111110 1100111 11100 1000110 1001011 1001010 1000011 1001111 101010 1000001 110000 110001 101010 1010011 111001 111011 101100 111110 110000 1011001 1000000 1000001 11101 part means, i cant get any meaning. 
#also i feal weird black controls, which are labelled in black on a black background, a small black light lights up black to let you know you've done it, is not the most practical gui. What is this? Some kind of galactic hyperhearse?