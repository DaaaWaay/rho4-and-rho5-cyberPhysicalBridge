import serial
import time

PORT = 'COM3' # Windows example. On Linux/Mac use '/dev/ttyUSB0' or '/dev/ttyACM0'
BAUDRATE = 9600
TIMEOUT = 1   # Seconds

def run_simple_serial():
    try:
        # Initialize serial connection
        with serial.Serial(port=PORT, baudrate=BAUDRATE, timeout=TIMEOUT) as ser:
            print(f"Connected to {PORT}")
            time.sleep(2)

            #Send first message
            message = input("Enter something to send to Il Matto: ")
            ser.write(message.encode('utf-8'))            
            print(f"Sent: {message.strip()}")

            # Sending and receiving
            while True:
                if ser.in_waiting > 0:
                    line = ser.readline().decode('utf-8').strip()
                    if line:
                        print(f"Received from Il Matto: {line}")
                        if line == "STOP":
                            break
                        message = input("Enter something to send to Il Matto: ")
                        ser.write(message.encode('utf-8'))            
                        print(f"Sent: {message.strip()}")
                        
                            
    except serial.SerialException as e:
        print(f"Error opening serial port: {e}")
    except KeyboardInterrupt:
        print("\nExiting Program")

if __name__ == "__main__":
    run_simple_serial()