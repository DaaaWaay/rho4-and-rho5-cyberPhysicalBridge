"""
bridgeAppUiST.py
================

Streamlit-based graphical user interface for the DAC Bridge application.

This is a web-based counterpart to the Tkinter GUI (``bridgeAppUi.py``). It
generates a sine or square waveform on the host, streams the target voltage
to the Il Matto board over UART, and plots the target and measured voltages
in real time using Altair.

Usage:
    streamlit run bridgeAppUiST.py
"""

import math
import time
from collections import deque

import altair as alt
import streamlit as st

from illmato_p5 import BUILD_SIGNATURE, IlMatto

# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------

UPDATE_MS: int = 5                                  # Control loop period (ms).
PLOT_MS: int = 10                                   # Plot refresh period (ms).
WINDOW_S: int = 1                                   # Visible time window (s).
HISTORY: int = WINDOW_S * 1000 // UPDATE_MS         # Number of samples retained.
MAX_VOLTAGE: float = 3.3                            # Board full-scale voltage (V).
BAUD_RATE: int = 9600                               # UART baud rate.
REPLY_TIMEOUT_S: float = 0.05                       # Serial read timeout (s).

SIGNATURE: str = BUILD_SIGNATURE                    # ">g\x1cFKJCO*A01*S9;,>0Y@A\x1d"

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

BG_COLOUR: str = "red"          # Page background.
BOX_BG: str = "black"           # Text box background.
BOX_FG: str = "white"           # Text box foreground.

THEME_CSS: str = f"""
<style>
    /* Page background */
    .stApp, [data-testid="stHeader"], [data-testid="stAppViewContainer"] {{
        background-color: {BG_COLOUR};
    }}

    /* General text on the red background */
    .stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3 {{
        color: {BOX_FG};
    }}

    /* Text boxes: inputs, number inputs, and select boxes */
    .stApp input,
    .stApp textarea,
    .stApp [data-baseweb="input"],
    .stApp [data-baseweb="input"] > div,
    .stApp [data-baseweb="select"] > div,
    .stApp [data-testid="stNumberInput"] button {{
        background-color: {BOX_BG} !important;
        color: {BOX_FG} !important;
        -webkit-text-fill-color: {BOX_FG} !important;
    }}
    .stApp [data-baseweb="select"] svg,
    .stApp [data-testid="stNumberInput"] button svg {{
        fill: {BOX_FG} !important;
    }}

    /* Drop-down menus */
    [data-baseweb="popover"] ul, [data-baseweb="popover"] li {{
        background-color: {BOX_BG} !important;
        color: {BOX_FG} !important;
    }}

    /* Buttons */
    .stApp .stButton > button {{
        background-color: {BOX_BG};
        color: {BOX_FG};
        border: 1px solid {BOX_FG};
    }}

    /* Readout and status boxes */
    .stApp [data-testid="stMarkdownContainer"] code,
    .stApp [data-testid="stAlert"] {{
        background-color: {BOX_BG} !important;
        color: {BOX_FG} !important;
    }}
</style>
"""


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


def make_chart(times: list, values: list, colour: str) -> alt.Chart:
    """Build an Altair line chart with a fixed y-axis and sliding x-axis.

    Args:
        times: Sample timestamps in seconds.
        values: Voltage values corresponding to ``times``.
        colour: Line colour as a CSS colour string.

    Returns:
        A configured Altair chart.
    """
    newest = times[-1] if times else 0.0
    x_min = max(0.0, newest - WINDOW_S)
    x_max = max(WINDOW_S, newest)
    chart_data = [{"t": t, "v": v} for t, v in zip(times, values)]

    return (
        alt.Chart(alt.Data(values=chart_data))
        .mark_line(color=colour, clip=True)
        .encode(
            x=alt.X("t:Q", title="Time (s)", scale=alt.Scale(domain=[x_min, x_max], nice=False)),
            y=alt.Y("v:Q", title="Voltage (V)", scale=alt.Scale(domain=[0, MAX_VOLTAGE + 0.2])),
        )
        .properties(height=250, background=BOX_BG)
        .configure_axis(labelColor=BOX_FG, titleColor=BOX_FG, gridColor="#444444", domainColor=BOX_FG)
        .configure_view(stroke=BOX_FG)
    )


# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

if "board" not in st.session_state:
    st.session_state.board = IlMatto(
        baudrate=BAUD_RATE,
        timeout=REPLY_TIMEOUT_S,
        max_voltage=MAX_VOLTAGE,
    )
    st.session_state.start_time = time.time()
    st.session_state.times = deque(maxlen=HISTORY)
    st.session_state.targets = deque(maxlen=HISTORY)
    st.session_state.measured = deque(maxlen=HISTORY)

board: IlMatto = st.session_state.board
data = st.session_state

# ---------------------------------------------------------------------------
# Page layout
# ---------------------------------------------------------------------------

st.markdown(THEME_CSS, unsafe_allow_html=True)
st.title("DAC Bridge (Streamlit Edition)")

plots, controls = st.columns([3, 1])

# -- Control panel ----------------------------------------------------------
with controls:
    st.subheader("Controls")
    port = st.selectbox("Port", board.list_ports())

    if board.is_connected():
        if st.button("Disconnect"):
            board.set_voltage(0.0)
            board.disconnect()
            st.rerun()
    else:
        if st.button("Connect"):
            result = board.connect(port)
            if result is True:
                board.clear_buffer()
                st.rerun()
            else:
                st.error(result)

    st.write("Status:", board.get_connection_status())

    st.subheader("Signal Generator")
    shape = st.selectbox("Waveform", ["Sine", "Square"])
    frequency = st.number_input("Frequency (Hz)", 0.0, 10.0, 1.0, 0.1)
    amplitude = st.number_input("Amplitude (V)", 0.0, MAX_VOLTAGE / 2, 1.0, 0.1)
    offset = st.number_input("Offset (V)", 0.0, MAX_VOLTAGE, MAX_VOLTAGE / 2, 0.1)

    running = st.toggle("Run")
    readouts = st.empty()

# -- Plot panel -------------------------------------------------------------
with plots:
    st.subheader("Target Voltage")
    target_plot = st.empty()
    st.subheader("Measured Voltage")
    real_plot = st.empty()


def draw_plots() -> None:
    """Render both voltage charts from the current session data."""
    times = list(data.times)
    target_plot.altair_chart(make_chart(times, list(data.targets), "#1f77b4"), width="stretch")
    real_plot.altair_chart(make_chart(times, list(data.measured), "#ff7f0e"), width="stretch")


draw_plots()

# ---------------------------------------------------------------------------
# Main control loop
# ---------------------------------------------------------------------------

last_plot: float = 0.0

while running and board.is_connected():
    t = time.time() - data.start_time
    target = clamp(waveform(shape, t, frequency, amplitude, offset))

    sent = board.set_voltage(target)
    real = board.read_voltage()

    if sent is not True:
        readouts.error(sent)
    elif isinstance(real, str):
        readouts.error(real)
    else:
        data.times.append(t)
        data.targets.append(target)
        data.measured.append(real)
        readouts.write(f"Target: `{target:.2f} V`  \nMeasured: `{real:.2f} V`")

    # Throttle redraws to at most once every PLOT_MS milliseconds.
    now = time.time()
    if (now - last_plot) * 1000 >= PLOT_MS:
        draw_plots()
        last_plot = now

    time.sleep(UPDATE_MS / 1000)
