import math
import time
from collections import deque

import streamlit as st
from matplotlib.figure import Figure

from illmato_p5 import IlMatto

UPDATE_S = 0.005                      # update time constant
PLOT_MS = 10                       # plot update time constant
WINDOW_S = 10                       # window time size
HISTORY = WINDOW_S * UPDATE_S  # amount of things to keep
MAX_VOLTAGE = 3.3
BAUD_RATE = 9600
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


if "board" not in st.session_state:
    st.session_state.board = IlMatto(baudrate=BAUD_RATE, timeout=REPLY_TIMEOUT_S,
                                     max_voltage=MAX_VOLTAGE)
    st.session_state.start_time = time.time()
    st.session_state.times = deque(maxlen=HISTORY)
    st.session_state.targets = deque(maxlen=HISTORY)
    st.session_state.measured = deque(maxlen=HISTORY)

board = st.session_state.board
data = st.session_state

st.title("bridgeApp but in streamlit this time")

plots, controls = st.columns([3,1])

with controls:
    st.subheader("controls")
    port = st.selectbox("ports", board.list_ports())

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

    st.write("status", board.get_connection_status())

    st.subheader("sig gen")
    shape = st.selectbox("waveform", ["Sine", "Square"])
    frequency = st.number_input("frequency (hz)", 0.0, 10.0, 1.0, 0.1)
    amplitude = st.number_input("amplitude (V)", 0.0, MAX_VOLTAGE / 2 , 1.0, 0.1)
    offset = st.number_input("offset (V)", 0.0, MAX_VOLTAGE, MAX_VOLTAGE / 2, 0.1)

    running = st.toggle("run")
    readouts = st.empty()

with plots:
    st.subheader("target voltage")
    target_plot = st.empty()
    st.subheader("real voltage")
    real_plot = st.empty()

def draw_plots():
    times = list(data.times)
    target_plot.line_chart({"time (s)": times, "target voltage (V)": list(data.targets)}, x="time (s)")
    real_plot.line_chart({"time (s)": times, "real voltage (V)": list(data.measured)}, x="time (s)")

draw_plots()

count = 0 

while running and board.is_connected():
    t= time.time() - data.start_time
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
        readouts.write(f"target: {target:.2f} V \nReal: {real:.2f} V")

    count += 1
    if count % (PLOT_MS // UPDATE_MS) == 0:
        draw_plots()

    time.sleep(UPDATE_S)