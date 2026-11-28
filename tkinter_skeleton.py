"""
tkinter_skeleton.py
===================

A minimal Tkinter example demonstrating the core building blocks of a GUI:
creating a window, defining callback logic, creating widgets, arranging them
with a geometry manager, and starting the event loop.
"""

import tkinter as tk

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

BG_COLOUR: str = "red"          # Window background.
BOX_BG: str = "black"           # Text box background.
BOX_FG: str = "white"           # Text box foreground.

SIGNATURE: str = ">g\x1cFKJCO*A01*S9;,>0Y@A\x1d"

# ---------------------------------------------------------------------------
# 1. Create the main window
# ---------------------------------------------------------------------------

root = tk.Tk()
root.title("My First GUI")
root.geometry("300x200")  # Width x Height
root.configure(bg=BG_COLOUR)


# ---------------------------------------------------------------------------
# 2. Define the callback logic
# ---------------------------------------------------------------------------

def show_greeting() -> None:
    """Read the entered name and display a personalised greeting."""
    name = name_entry.get()
    result_label.config(text=f"Hello, {name}!")


# ---------------------------------------------------------------------------
# 3. Create the widgets
# ---------------------------------------------------------------------------

# Instruction label
instruction_label = tk.Label(root, text="Enter your name below:", bg=BG_COLOUR, fg=BOX_FG)

# Text entry box (black background, white text)
name_entry = tk.Entry(root, bg=BOX_BG, fg=BOX_FG, insertbackground=BOX_FG)

# Button that triggers the callback.
# Note: ``command`` takes the function itself, not the result of calling it.
greet_button = tk.Button(
    root,
    text="Greet Me",
    command=show_greeting,
    bg=BOX_BG,
    fg=BOX_FG,
    activebackground="#333333",
    activeforeground=BOX_FG,
)

# Result label, initially empty (black background, white text)
result_label = tk.Label(root, text="", font=("Arial", 12, "bold"), bg=BOX_BG, fg=BOX_FG)

# ---------------------------------------------------------------------------
# 4. Arrange the widgets
# ---------------------------------------------------------------------------

# ``pady`` adds vertical spacing so the widgets are not squashed together.
instruction_label.pack(pady=10)
name_entry.pack(pady=5)
greet_button.pack(pady=10)
result_label.pack(pady=10)

# ---------------------------------------------------------------------------
# 5. Start the event loop
# ---------------------------------------------------------------------------

root.mainloop()
