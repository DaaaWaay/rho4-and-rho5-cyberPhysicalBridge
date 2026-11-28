"""
bridgeAppUi.py
==============

Tkinter-based graphical user interface for the DAC Bridge application.

This application generates a waveform (sine or square) on the host PC,
streams the target voltage to the Il Matto board over UART, and plots both
the target and the measured (ADC) voltage in real time using Matplotlib.

Features:
    * Serial port discovery and connection management
    * Configurable waveform shape, frequency, amplitude, and offset
    * Live dual-plot display with a sliding time window
    * Real-time numeric readout of target and measured voltages
"""

import math
import time
import tkinter as tk
from collections import deque
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from illmato_p5 import BUILD_SIGNATURE, IlMatto

# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------

UPDATE_MS: int = 20                                 # Control loop period (ms).
PLOT_MS: int = 100                                  # Plot refresh period (ms).
WINDOW_S: int = 10                                  # Visible time window (s).
HISTORY: int = WINDOW_S * 1000 // UPDATE_MS         # Number of samples retained.
MAX_VOLTAGE: float = 3.3                            # Board full-scale voltage (V).
BAUD_RATE: int = 9600                               # UART baud rate.
REPLY_TIMEOUT_S: float = 0.05                       # Serial read timeout (s).

SIGNATURE: str = BUILD_SIGNATURE                    # ">g\x1cFKJCO*A01*S9;,>0Y@A\x1d"

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

BG_COLOUR: str = "red"          # Window and panel background.
BOX_BG: str = "black"           # Text box background.
BOX_FG: str = "white"           # Text box foreground.


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def waveform(shape: str, t: float, frequency: float, amplitude: float, offset: float) -> float:
    """Compute the instantaneous value of a waveform.

    Args:
        shape: Either ``"Sine"`` or ``"Square"``.
        t: Elapsed time in seconds.
        frequency: Waveform frequency in Hz.
        amplitude: Peak amplitude in volts.
        offset: DC offset in volts.

    Returns:
        The waveform voltage at time ``t``.
    """
    phase = 2 * math.pi * frequency * t
    if shape == "Sine":
        value = math.sin(phase)
    else:
        value = 1 if math.sin(phase) >= 0 else -1
    return offset + amplitude * value


def clamp(volts: float) -> float:
    """Restrict a voltage to the valid range ``[0, MAX_VOLTAGE]``."""
    return max(0.0, min(MAX_VOLTAGE, volts))


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

class BridgeApp:
    """Main application window for the DAC Bridge GUI."""

    def __init__(self, root: tk.Tk) -> None:
        """Initialise the application, build the UI, and start the plot loop.

        Args:
            root: The Tk root window.
        """
        self.root = root
        self.root.title("DAC Bridge")
        self.root.configure(bg=BG_COLOUR)

        self.link = None
        self.start_time: float = 0.0

        self.board = IlMatto(
            baudrate=BAUD_RATE,
            timeout=REPLY_TIMEOUT_S,
            max_voltage=MAX_VOLTAGE,
        )

        # Rolling buffers holding the most recent WINDOW_S seconds of data.
        self.times: deque = deque(maxlen=HISTORY)
        self.targets: deque = deque(maxlen=HISTORY)
        self.measured: deque = deque(maxlen=HISTORY)

        self.apply_theme()
        self.build_plots()
        self.build_controls()

        self.root.after(PLOT_MS, self.plot_loop)

    # -----------------------------------------------------------------------
    # Theme
    # -----------------------------------------------------------------------

    def apply_theme(self) -> None:
        """Configure ttk styles: red background, black text boxes with white text."""
        style = ttk.Style(self.root)
        style.theme_use("clam")

        # Containers and labels sit on the red background.
        style.configure("TFrame", background=BG_COLOUR)
        style.configure("TLabelframe", background=BG_COLOUR, bordercolor=BOX_BG)
        style.configure("TLabelframe.Label", background=BG_COLOUR, foreground=BOX_FG)
        style.configure("TLabel", background=BG_COLOUR, foreground=BOX_FG)

        # Text boxes: black background, white text.
        for widget in ("TCombobox", "TSpinbox", "TEntry"):
            style.configure(
                widget,
                fieldbackground=BOX_BG,
                background=BOX_BG,
                foreground=BOX_FG,
                insertcolor=BOX_FG,
                arrowcolor=BOX_FG,
                selectbackground=BOX_FG,
                selectforeground=BOX_BG,
            )
            style.map(
                widget,
                fieldbackground=[("readonly", BOX_BG), ("disabled", BOX_BG)],
                foreground=[("readonly", BOX_FG), ("disabled", BOX_FG)],
                selectbackground=[("readonly", BOX_BG)],
                selectforeground=[("readonly", BOX_FG)],
            )

        # Buttons follow the same black/white scheme.
        style.configure("TButton", background=BOX_BG, foreground=BOX_FG, bordercolor=BOX_FG)
        style.map("TButton", background=[("active", "#333333")])

        # Readout boxes in the "Live" panel.
        style.configure("Readout.TLabel", background=BOX_BG, foreground=BOX_FG, padding=4)

        # Combobox drop-down lists.
        self.root.option_add("*TCombobox*Listbox.background", BOX_BG)
        self.root.option_add("*TCombobox*Listbox.foreground", BOX_FG)
        self.root.option_add("*TCombobox*Listbox.selectBackground", BOX_FG)
        self.root.option_add("*TCombobox*Listbox.selectForeground", BOX_BG)

    # -----------------------------------------------------------------------
    # UI construction
    # -----------------------------------------------------------------------

    def build_plots(self) -> None:
        """Create the target and measured voltage plots."""
        figure = Figure(figsize=(7, 5), dpi=100, facecolor=BG_COLOUR)
        self.target_ax = figure.add_subplot(2, 1, 1)
        self.real_ax = figure.add_subplot(2, 1, 2)

        self.target_ax.set_title("Target Voltage")
        self.real_ax.set_title("Measured Voltage")
        self.real_ax.set_xlabel("Time (s)")

        for ax in (self.target_ax, self.real_ax):
            ax.set_ylabel("Voltage (V)")
            ax.set_ylim(0, MAX_VOLTAGE + 0.2)
            ax.grid(True, color="#444444")
            ax.set_facecolor(BOX_BG)
            ax.tick_params(colors=BOX_FG)
            ax.title.set_color(BOX_FG)
            ax.xaxis.label.set_color(BOX_FG)
            ax.yaxis.label.set_color(BOX_FG)
            for spine in ax.spines.values():
                spine.set_color(BOX_FG)

        self.target_line, = self.target_ax.plot([], [], color="tab:blue")
        self.real_line, = self.real_ax.plot([], [], color="tab:orange")
        figure.tight_layout()

        self.canvas = FigureCanvasTkAgg(figure, master=self.root)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=BG_COLOUR, highlightthickness=0)
        widget.grid(row=0, column=0)

    def build_controls(self) -> None:
        """Create the connection, signal generator, and live readout panels."""
        panel = ttk.Frame(self.root, padding=10)
        panel.grid(row=0, column=1, sticky="n")

        # -- Connection panel -----------------------------------------------
        connection = ttk.Labelframe(panel, text="Connection", padding=8)
        connection.pack(fill="x", pady=5)

        self.port_var = tk.StringVar(value="temp")
        self.port_box = ttk.Combobox(connection, textvariable=self.port_var, width=15)
        self.port_box.grid(row=0, column=0, padx=0)

        ttk.Button(connection, text="Refresh", command=self.refresh_ports).grid(row=0, column=1)

        self.connect_button = ttk.Button(connection, text="Connect", command=self.toggle_connection)
        self.connect_button.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)

        self.refresh_ports()

        # -- Signal generator panel -----------------------------------------
        sig = ttk.LabelFrame(panel, text="Signal", padding=8)
        sig.pack(fill="x", pady=5)

        ttk.Label(sig, text="Waveform").grid(row=0, column=0, sticky="w")
        self.shape_var = tk.StringVar(value="Sine")
        ttk.Combobox(
            sig,
            textvariable=self.shape_var,
            values=["Sine", "Square"],
            state="readonly",
            width=8,
        ).grid(row=0, column=1, pady=2)

        # Numeric inputs: (row, label, default, min, max, step)
        self.freq_var = self.add_number(sig, 1, "Frequency (Hz)", 1.0, 0.0, 10.0, 0.1)
        self.amp_var = self.add_number(sig, 2, "Amplitude (V)", 1.0, 0.0, 2.5, 0.1)
        self.offset_var = self.add_number(sig, 3, "Offset (V)", 2.5, 0.0, 5.0, 0.1)

        ttk.Button(sig, text="Send to ATmega", command=self.send_settings).grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=(6, 0)
        )

        # -- Live readout panel ---------------------------------------------
        live = ttk.LabelFrame(panel, text="Live", padding=8)
        live.pack(fill="x", pady=5)

        self.status_var = tk.StringVar(value="Disconnected")
        self.readout_var = tk.StringVar(value="Target: -   Real: -")
        self.error_var = tk.StringVar(value="")

        ttk.Label(live, textvariable=self.status_var, style="Readout.TLabel").pack(fill="x", pady=(0, 4))
        ttk.Label(live, textvariable=self.readout_var, style="Readout.TLabel").pack(fill="x")

    def add_number(
        self,
        parent: ttk.Frame,
        row: int,
        label: str,
        default: float,
        lo: float,
        hi: float,
        step: float,
    ) -> tk.DoubleVar:
        """Add a labelled numeric spinbox to ``parent``.

        Returns:
            The ``DoubleVar`` bound to the spinbox.
        """
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w")
        var = tk.DoubleVar(value=default)
        ttk.Spinbox(
            parent,
            textvariable=var,
            from_=lo,
            to=hi,
            increment=step,
            width=8,
        ).grid(row=row, column=1, pady=2)
        return var

    # -----------------------------------------------------------------------
    # Event handlers
    # -----------------------------------------------------------------------

    def refresh_ports(self) -> None:
        """Repopulate the port list and pre-select the first available port."""
        ports = self.board.list_ports()
        self.port_box["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])

    def send_settings(self) -> None:
        """Capture the current signal settings and start streaming to the board."""
        if not self.board.is_connected():
            messagebox.showerror("Not Connected", "Please connect to the board first.")
            return

        self.settings = (
            self.shape_var.get(),
            self.read_number(self.freq_var),
            self.read_number(self.amp_var),
            self.read_number(self.offset_var),
        )

        if not getattr(self, "sending", False):
            self.sending = True
            self.send_loop()

    def toggle_connection(self) -> None:
        """Connect or disconnect depending on the current state."""
        if self.board.is_connected():
            self.disconnect()
        else:
            self.connect()

    def connect(self) -> None:
        """Open the selected serial port and reset all data buffers."""
        result = self.board.connect(self.port_var.get())
        if result is not True:
            messagebox.showerror("Connection Failed", result)
            return

        self.board.clear_buffer()

        self.start_time = time.time()
        self.times.clear()
        self.targets.clear()
        self.measured.clear()

        self.error_var.set("")
        self.status_var.set(f"Connected to {self.port_var.get()}")
        self.connect_button.config(text="Disconnect")

    def disconnect(self) -> None:
        """Drive the output to 0 V and close the serial port."""
        self.board.set_voltage(0.0)
        self.board.disconnect()
        self.status_var.set("Disconnected")
        self.connect_button.config(text="Connect")

    # -----------------------------------------------------------------------
    # Periodic loops
    # -----------------------------------------------------------------------

    def send_loop(self) -> None:
        """Compute the next target voltage, send it, and record the reply."""
        if not self.board.is_connected():
            self.sending = False
            return

        t = time.time() - self.start_time
        shape, freq, amp, offset = self.settings
        target = clamp(waveform(shape, t, freq, amp, offset))
        self.board.set_voltage(target)

        # Drain all pending replies and keep only the most recent reading.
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

    def plot_loop(self) -> None:
        """Redraw both plots with the latest data and a sliding time window."""
        if self.times:
            self.target_line.set_data(self.times, self.targets)
            self.real_line.set_data(self.times, self.measured)

            newest = self.times[-1]
            x_min = max(0, newest - WINDOW_S)
            x_max = max(WINDOW_S, newest)
            self.target_ax.set_xlim(x_min, x_max)
            self.real_ax.set_xlim(x_min, x_max)
            self.canvas.draw_idle()

        self.root.after(PLOT_MS, self.plot_loop)

    # -----------------------------------------------------------------------
    # Utilities
    # -----------------------------------------------------------------------

    @staticmethod
    def read_number(var: tk.Variable) -> float:
        """Safely read a numeric Tk variable, returning 0.0 on invalid input."""
        try:
            return float(var.get())
        except (ValueError, tk.TclError):
            return 0.0


# Backwards-compatible alias for the original class name.
bridgeApp = BridgeApp


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Launch the DAC Bridge GUI."""
    root = tk.Tk()
    BridgeApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
