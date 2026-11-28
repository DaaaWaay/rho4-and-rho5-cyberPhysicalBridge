"""
serial_skeleton.py
==================

A minimal command-line example demonstrating bidirectional serial
communication with the Il Matto board using ``pyserial``.

The script opens the configured port, sends a user-entered message, and then
enters a loop in which it prints each line received from the board and
prompts for the next message. The loop terminates when the board sends
``"STOP"`` or the user presses Ctrl+C.
"""

import time

import serial

# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------

PORT: str = "COM3"      # Windows example. On Linux/macOS use '/dev/ttyUSB0' or '/dev/ttyACM0'.
BAUDRATE: int = 9600    # UART baud rate.
TIMEOUT: float = 1      # Read timeout in seconds.

SIGNATURE: str = ">g\x1cFKJCO*A01*S9;,>0Y@A\x1d"


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def run_simple_serial() -> None:
    """Run an interactive send/receive session with the Il Matto board."""
    try:
        # Open the serial connection; the context manager closes it on exit.
        with serial.Serial(port=PORT, baudrate=BAUDRATE, timeout=TIMEOUT) as ser:
            print(f"Connected to {PORT}")
            time.sleep(2)  # Allow the board time to reset after the port opens.

            # Send the initial message.
            message = input("Enter something to send to Il Matto: ")
            ser.write(message.encode("utf-8"))
            print(f"Sent: {message.strip()}")

            # Alternate between receiving and sending.
            while True:
                if ser.in_waiting > 0:
                    line = ser.readline().decode("utf-8").strip()
                    if line:
                        print(f"Received from Il Matto: {line}")
                        if line == "STOP":
                            break

                        message = input("Enter something to send to Il Matto: ")
                        ser.write(message.encode("utf-8"))
                        print(f"Sent: {message.strip()}")

    except serial.SerialException as e:
        print(f"Error opening serial port: {e}")
    except KeyboardInterrupt:
        print("\nExiting program.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    run_simple_serial()
