# ilmatto.py

import serial
from serial.tools import list_ports

STEPS = 256          # 8-bit values: 256 steps across 0 V to max_voltage
MAX_BYTE = 255       # highest value a single byte can hold

class ErrorHandler:#all errors that are seen get passed through this class and get seen to be repsonded to

    def __init__(self):
        self.error_log = [] #errors seen in running the prgrm are logged here

    def log_error(self, message):

        self.error_log.append(message) #error saved for debugging and apssing to other funcitons in class
        print(f"[ERROR] {message}")
        return message

    def invalid_port(self):
        return self.log_error("Invalid COM Port")

    def connection_failed(self):
        return self.log_error("Connection Failed")

    def connection_lost(self):
        return self.log_error("Connection Lost")

    def board_not_connected(self):
        return self.log_error("Board Not Connected")

    def no_reply(self):
        return self.log_error("No Rely")

    def timeout(self):
        return self.log_error("Communication Timeout")

    def serial_noise(self):
        return self.log_error("Bad Serial Data")

    def invalid_voltage(self):
        return self.log_error("Voltage Invalid value")

    def voltage_out_of_range(self):
        return self.log_error("Voltage Out Of Range")

    def invalid_pwm(self):
        return self.log_error("PWM Invalid value")

    def pwm_out_of_range(self):
        return self.log_error("PWM Must Be Between 0 And 255")

    def invalid_pid(self):
        return self.log_error("Invalid PID Values")

    def adc_read_failed(self):
        return self.log_error("ADC Read Bad")

    def get_error_log(self):
        return self.error_log


class IlMatto:
#should cover all tasks incudid 3.3 needed by the gui this is the standrd path for the communaciton to take if no errors encoutnered 
    def __init__(
        self,
        baudrate=9600,
        timeout=1,
        max_voltage=3.3
    ):

        self.ser = None
        self.baudrate = baudrate #uart config
        self.timeout = timeout
        self.max_voltage = max_voltage #thersholds voltage 
        self.kp = 0#pid vlaues stored
        self.ki = 0
        self.kd = 0
        self.errors = ErrorHandler()

    def list_ports(self): #connection methods for the illmatoo

        return [
            port.device
            for port in list_ports.comports()
        ]

    def connect(self, port):#connecting methods like veiwing all ports 

        if port not in self.list_ports():
            return self.errors.invalid_port()

        try:

            self.ser = serial.Serial(
                port=port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )

            return True

        except Exception:

            return self.errors.connection_failed()

    def disconnect(self):#closes connection

        if self.is_connected():
            self.ser.close()

        return True

    def is_connected(self):

        return (
            self.ser is not None
            and self.ser.is_open
        )

    def get_connection_status(self):

        if self.is_connected():
            return "Connected"

        return "Disconnected"

    #serial methods of connection usign cable

    def clear_buffer(self):

        if self.is_connected():

            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()

    def send_byte(self, value):

        if not self.is_connected():
            return self.errors.board_not_connected()

        try:
            self.ser.write(
                bytes([int(value)])
            )
            return True

        except Exception:
            return self.errors.connection_lost()

    def receive_byte(self):

        if not self.is_connected():
            return self.errors.board_not_connected()
        try:

            data = self.ser.read(1)
            if len(data) == 0:
                return self.errors.no_reply()

            return data[0]

        except Exception:

            return self.errors.connection_lost()

    def ping_board(self):
        result = self.read_adc()

        return isinstance(result, int) #validation methods

    def validate_pwm(self, pwm):

        try:
            pwm = int(pwm)
        except ValueError:
            return False
        return 0 <= pwm <= 255

    def validate_voltage(self, voltage):

        try:
            voltage = float(voltage)
        except ValueError:
            return False
        return (
            0 <= voltage <= self.max_voltage
        )

    def validate_pid(
        self,
        kp,
        ki,
        kd
    ):

        try:

            float(kp)
            float(ki)
            float(kd)

            return True

        except ValueError:

            return False

    #PWM methods

    def set_pwm(self, pwm):

        if not self.validate_pwm(pwm):
            return self.errors.pwm_out_of_range()

        return self.send_byte(pwm)

    #ADC methods

    def read_adc(self):

        adc = self.receive_byte()

        if isinstance(adc, str):
            return adc

        return adc    #conversion methods

    def voltage_to_pwm(self, voltage):
        # 256 steps over 0 V to max_voltage; max_voltage itself would be 256,
        # which does not fit in a byte, so cap it at 255
        pwm = int(
            (voltage / self.max_voltage)
            * STEPS
        )
        return min(pwm, MAX_BYTE)

    def pwm_to_voltage(self, pwm):

        return (
            pwm / STEPS
        ) * self.max_voltage

    def adc_to_voltage(self, adc):

        return (
            adc / STEPS
        ) * self.max_voltage#high voltages methods

    def set_voltage(self, voltage):

        if not self.validate_voltage(voltage):
            return self.errors.invalid_voltage()

        pwm = self.voltage_to_pwm(
            float(voltage)
        )
        return self.set_pwm(pwm)

    def read_voltage(self):

        adc = self.read_adc()
        if not isinstance(adc, int):
            return adc
        return self.adc_to_voltage(adc)

    def get_voltage_string(self):

        voltage = self.read_voltage()
        if isinstance(voltage, str):
            return voltage
        return f"{voltage:.2f} V"

    def set_pid( # this shodul cover th e3.3 stuff i think
        self,
        kp,
        ki,
        kd
    ):

        if not self.validate_pid(
            kp,
            ki,
            kd
        ):
            return self.errors.invalid_pid()

        self.kp = float(kp)
        self.ki = float(ki)
        self.kd = float(kd)

        return True

    def get_pid(self):

        return {
            "kp": self.kp,
            "ki": self.ki,
            "kd": self.kd
        }

    def get_board_data(self):#helper methods

        return {

            "connected":
            self.is_connected(),

            "status":
            self.get_connection_status(),

            "voltage":
            self.read_voltage(),

            "pid":
            self.get_pid()
        }

    def reset(self):

        self.clear_buffer()

        self.kp = 0
        self.ki = 0
        self.kd = 0

        return True

    def shutdown(self):

        self.disconnect()

        return True
