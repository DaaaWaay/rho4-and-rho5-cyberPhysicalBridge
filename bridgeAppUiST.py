import math
import time
from collections import deque

import streamlit as st
import altair as alt

from illmato_p5 import IlMatto

UPDATE_MS = 5                      # update time constant
PLOT_MS = 10                     # plot update time constant (streamlit can't redraw much faster)
WINDOW_S = 1                       # window time size
HISTORY = WINDOW_S * 1000 // UPDATE_MS   # amount of things to keep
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

def make_chart(times, values, colour):
    # fixed y axis and a sliding WINDOW_S x axis, same as the tkinter version
    newest = times[-1] if times else 0.0
    x_min = max(0.0, newest - WINDOW_S)
    x_max = max(WINDOW_S, newest)
    chart_data = [{"t": t, "v": v} for t, v in zip(times, values)]
    return (
        alt.Chart(alt.Data(values=chart_data))
        .mark_line(color=colour, clip=True)
        .encode(
            x=alt.X("t:Q", title="time (s)", scale=alt.Scale(domain=[x_min, x_max], nice=False)),
            y=alt.Y("v:Q", title="voltage (V)", scale=alt.Scale(domain=[0, MAX_VOLTAGE + 0.2])),
        )
        .properties(height=250)
    )

def draw_plots():
    times = list(data.times)
    target_plot.altair_chart(make_chart(times, list(data.targets), "#1f77b4"), width="stretch")
    real_plot.altair_chart(make_chart(times, list(data.measured), "#ff7f0e"), width="stretch")

draw_plots()

last_plot = 0.0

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

    now = time.time()
    if (now - last_plot) * 1000 >= PLOT_MS:     # only redraw every PLOT_MS
        draw_plots()
        last_plot = now

    time.sleep(UPDATE_MS / 1000)