import tkinter as tk
from tkinter import messagebox

root = tk.Tk()
root.title("My First GUI")
root.geometry("300x200") # Width x Height

# 2. Define the function (Logic)
def show_greeting():
    # Get text from the Entry widget
    name = name_entry.get()
    result_label.config(text=f"Hello, {name}!")

# 3. Create Widgets
# A Label instruction
instruction_label = tk.Label(root, text="Enter your name below:")

# An Entry box for typing
name_entry = tk.Entry(root)

# A Button to trigger the function
# Note: 'command' links the click to the function name (without parentheses)
greet_button = tk.Button(root, text="Greet Me", command=show_greeting)

# An empty Label to display the result later
result_label = tk.Label(root, text="", font=("Arial", 12, "bold"))

# 4. Place Widgets on the screen (Using pack for simplicity)
# pady adds vertical padding so widgets aren't squashed together
instruction_label.pack(pady=10)
name_entry.pack(pady=5)
greet_button.pack(pady=10)
result_label.pack(pady=10)

# 5. Start the Event Loop
root.mainloop()