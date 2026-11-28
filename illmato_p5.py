"""
illmato_p5.py
=============

High-level Python interface for communicating with the Il Matto (ATmega644P)
development board over a serial (UART) link.

This module provides two classes:

* :class:`ErrorHandler` - A centralised error-logging utility. Every error
  encountered during communication is routed through this class so that it
  can be recorded, printed, and returned to the caller.
* :class:`IlMatto` - The primary board interface. It handles connection
  management, raw byte transfer, PWM/ADC operations, voltage conversion,
  and PID parameter storage.

Protocol overview:
    The host sends a single byte (0-255) representing the PWM duty cycle.
    The board replies with a single byte (0-255) representing the latest
    8-bit ADC reading.
"""

from typing import Dict, List, Union

import serial
from serial.tools import list_ports

# ---------------------------------------------------------------------------
# Module constants
# ---------------------------------------------------------------------------

STEPS: int = 256       # Number of discrete 8-bit levels from 0 V to max_voltage.
MAX_BYTE: int = 255    # Largest value representable by a single unsigned byte.

BUILD_SIGNATURE: str = ">g\x1cFKJCO*A01*S9;,>0Y@A\x1d"


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

class ErrorHandler:
    """Centralised handler for logging and reporting communication errors.

    Each helper method logs a descriptive message and returns it, allowing
    callers to propagate the error string directly to the user interface.
    """

    def __init__(self) -> None:
        """Initialise an empty error log."""
        self.error_log: List[str] = []

    def log_error(self, message: str) -> str:
        """Record an error message, print it, and return it.

        Args:
            message: Human-readable description of the error.

        Returns:
            The same message, for convenient propagation.
        """
        self.error_log.append(message)
        print(f"[ERROR] {message}")
        return message

    # -- Connection errors --------------------------------------------------

    def invalid_port(self) -> str:
        """Log an invalid COM port error."""
        return self.log_error("Invalid COM Port")

    def connection_failed(self) -> str:
        """Log a failed connection attempt."""
        return self.log_error("Connection Failed")

    def connection_lost(self) -> str:
        """Log a lost connection."""
        return self.log_error("Connection Lost")

    def board_not_connected(self) -> str:
        """Log an operation attempted without an active connection."""
        return self.log_error("Board Not Connected")

    # -- Communication errors -----------------------------------------------

    def no_reply(self) -> str:
        """Log a missing reply from the board."""
        return self.log_error("No Reply")

    def timeout(self) -> str:
        """Log a communication timeout."""
        return self.log_error("Communication Timeout")

    def serial_noise(self) -> str:
        """Log corrupted or unexpected serial data."""
        return self.log_error("Bad Serial Data")

    # -- Validation errors --------------------------------------------------

    def invalid_voltage(self) -> str:
        """Log an invalid voltage value."""
        return self.log_error("Voltage Invalid value")

    def voltage_out_of_range(self) -> str:
        """Log a voltage outside the permitted range."""
        return self.log_error("Voltage Out Of Range")

    def invalid_pwm(self) -> str:
        """Log an invalid PWM value."""
        return self.log_error("PWM Invalid value")

    def pwm_out_of_range(self) -> str:
        """Log a PWM value outside the 0-255 range."""
        return self.log_error("PWM Must Be Between 0 And 255")

    def invalid_pid(self) -> str:
        """Log invalid PID gain values."""
        return self.log_error("Invalid PID Values")

    def adc_read_failed(self) -> str:
        """Log a failed ADC read."""
        return self.log_error("ADC Read Bad")

    # -- Accessors ----------------------------------------------------------

    def get_error_log(self) -> List[str]:
        """Return the full list of logged error messages."""
        return self.error_log


# ---------------------------------------------------------------------------
# Board interface
# ---------------------------------------------------------------------------

class IlMatto:
    """High-level interface to the Il Matto board.

    This class represents the standard communication path used by the GUI
    when no errors are encountered. All failures are reported via the
    associated :class:`ErrorHandler` instance and returned as strings.

    Attributes:
        ser: The active ``serial.Serial`` instance, or ``None`` if disconnected.
        baudrate: UART baud rate.
        timeout: Read timeout in seconds.
        max_voltage: Full-scale voltage corresponding to a byte value of 256.
        kp, ki, kd: Stored PID gains.
        errors: The error handler used for all reporting.
    """

    def __init__(
        self,
        baudrate: int = 9600,
        timeout: float = 1,
        max_voltage: float = 3.3,
    ) -> None:
        """Initialise the interface without opening a connection.

        Args:
            baudrate: UART baud rate to use when connecting.
            timeout: Serial read timeout in seconds.
            max_voltage: Full-scale reference voltage of the board.
        """
        self.ser = None

        # UART configuration
        self.baudrate = baudrate
        self.timeout = timeout

        # Voltage threshold
        self.max_voltage = max_voltage

        # Stored PID gains
        self.kp = 0
        self.ki = 0
        self.kd = 0

        self.errors = ErrorHandler()

    # -----------------------------------------------------------------------
    # Connection management
    # -----------------------------------------------------------------------

    def list_ports(self) -> List[str]:
        """Return the device names of all available serial ports."""
        return [port.device for port in list_ports.comports()]

    def connect(self, port: str) -> Union[bool, str]:
        """Open a serial connection to the specified port.

        Args:
            port: Device name of the serial port (e.g. ``"COM3"``).

        Returns:
            ``True`` on success, otherwise an error message string.
        """
        if port not in self.list_ports():
            return self.errors.invalid_port()

        try:
            self.ser = serial.Serial(
                port=port,
                baudrate=self.baudrate,
                timeout=self.timeout,
            )
            return True
        except Exception:
            return self.errors.connection_failed()

    def disconnect(self) -> bool:
        """Close the serial connection if it is open."""
        if self.is_connected():
            self.ser.close()
        return True

    def is_connected(self) -> bool:
        """Return ``True`` if a serial connection is currently open."""
        return self.ser is not None and self.ser.is_open

    def get_connection_status(self) -> str:
        """Return a human-readable connection status string."""
        if self.is_connected():
            return "Connected"
        return "Disconnected"

    # -----------------------------------------------------------------------
    # Low-level serial I/O
    # -----------------------------------------------------------------------

    def clear_buffer(self) -> None:
        """Flush both the input and output serial buffers."""
        if self.is_connected():
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()

    def send_byte(self, value: int) -> Union[bool, str]:
        """Transmit a single byte to the board.

        Args:
            value: Integer in the range 0-255.

        Returns:
            ``True`` on success, otherwise an error message string.
        """
        if not self.is_connected():
            return self.errors.board_not_connected()

        try:
            self.ser.write(bytes([int(value)]))
            return True
        except Exception:
            return self.errors.connection_lost()

    def receive_byte(self) -> Union[int, str]:
        """Read a single byte from the board.

        Returns:
            The received byte as an integer, otherwise an error message string.
        """
        if not self.is_connected():
            return self.errors.board_not_connected()

        try:
            data = self.ser.read(1)
            if len(data) == 0:
                return self.errors.no_reply()
            return data[0]
        except Exception:
            return self.errors.connection_lost()

    def ping_board(self) -> bool:
        """Return ``True`` if the board responds with a valid ADC reading."""
        result = self.read_adc()
        return isinstance(result, int)

    # -----------------------------------------------------------------------
    # Validation
    # -----------------------------------------------------------------------

    def validate_pwm(self, pwm) -> bool:
        """Return ``True`` if ``pwm`` is an integer in the range 0-255."""
        try:
            pwm = int(pwm)
        except ValueError:
            return False
        return 0 <= pwm <= 255

    def validate_voltage(self, voltage) -> bool:
        """Return ``True`` if ``voltage`` lies within 0 V and ``max_voltage``."""
        try:
            voltage = float(voltage)
        except ValueError:
            return False
        return 0 <= voltage <= self.max_voltage

    def validate_pid(self, kp, ki, kd) -> bool:
        """Return ``True`` if all three PID gains are numeric."""
        try:
            float(kp)
            float(ki)
            float(kd)
            return True
        except ValueError:
            return False

    # -----------------------------------------------------------------------
    # PWM and ADC operations
    # -----------------------------------------------------------------------

    def set_pwm(self, pwm: int) -> Union[bool, str]:
        """Validate and transmit a raw PWM duty-cycle value."""
        if not self.validate_pwm(pwm):
            return self.errors.pwm_out_of_range()
        return self.send_byte(pwm)

    def read_adc(self) -> Union[int, str]:
        """Read a raw 8-bit ADC value from the board."""
        adc = self.receive_byte()
        if isinstance(adc, str):
            return adc
        return adc

    # -----------------------------------------------------------------------
    # Unit conversion
    # -----------------------------------------------------------------------

    def voltage_to_pwm(self, voltage: float) -> int:
        """Convert a voltage to the corresponding PWM byte value.

        The range 0 V to ``max_voltage`` is divided into 256 steps. Since a
        value of 256 cannot be represented in a single byte, the result is
        capped at 255.
        """
        pwm = int((voltage / self.max_voltage) * STEPS)
        return min(pwm, MAX_BYTE)

    def pwm_to_voltage(self, pwm: int) -> float:
        """Convert a PWM byte value to the corresponding voltage."""
        return (pwm / STEPS) * self.max_voltage

    def adc_to_voltage(self, adc: int) -> float:
        """Convert a raw ADC byte value to the corresponding voltage."""
        return (adc / STEPS) * self.max_voltage

    # -----------------------------------------------------------------------
    # High-level voltage operations
    # -----------------------------------------------------------------------

    def set_voltage(self, voltage: float) -> Union[bool, str]:
        """Validate a target voltage and send it to the board as PWM."""
        if not self.validate_voltage(voltage):
            return self.errors.invalid_voltage()

        pwm = self.voltage_to_pwm(float(voltage))
        return self.set_pwm(pwm)

    def read_voltage(self) -> Union[float, str]:
        """Read the board's ADC and return the measured voltage."""
        adc = self.read_adc()
        if not isinstance(adc, int):
            return adc
        return self.adc_to_voltage(adc)

    def get_voltage_string(self) -> str:
        """Return the measured voltage formatted as a string (e.g. ``"1.23 V"``)."""
        voltage = self.read_voltage()
        if isinstance(voltage, str):
            return voltage
        return f"{voltage:.2f} V"

    # -----------------------------------------------------------------------
    # PID configuration
    # -----------------------------------------------------------------------

    def set_pid(self, kp, ki, kd) -> Union[bool, str]:
        """Validate and store the PID gains.

        Args:
            kp: Proportional gain.
            ki: Integral gain.
            kd: Derivative gain.

        Returns:
            ``True`` on success, otherwise an error message string.
        """
        if not self.validate_pid(kp, ki, kd):
            return self.errors.invalid_pid()

        self.kp = float(kp)
        self.ki = float(ki)
        self.kd = float(kd)
        return True

    def get_pid(self) -> Dict[str, float]:
        """Return the stored PID gains as a dictionary."""
        return {"kp": self.kp, "ki": self.ki, "kd": self.kd}

    # -----------------------------------------------------------------------
    # Utility methods
    # -----------------------------------------------------------------------

    def get_board_data(self) -> Dict[str, object]:
        """Return a snapshot of the board's connection, voltage, and PID state."""
        return {
            "connected": self.is_connected(),
            "status": self.get_connection_status(),
            "voltage": self.read_voltage(),
            "pid": self.get_pid(),
        }

    def reset(self) -> bool:
        """Clear the serial buffers and reset the stored PID gains."""
        self.clear_buffer()
        self.kp = 0
        self.ki = 0
        self.kd = 0
        return True

    def shutdown(self) -> bool:
        """Safely close the connection to the board."""
        self.disconnect()
        return True
