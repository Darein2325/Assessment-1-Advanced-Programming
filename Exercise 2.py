import tkinter as tk
from tkinter import messagebox
import random

# Load jokes from file
def load_jokes(file_path):
    jokes = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if '?' in line:
                    setup, punch = line.split('?', 1)
                    jokes.append((setup.strip() + '?', punch.strip()))
    except FileNotFoundError:
        messagebox.showerror("Error", "randomjokes.txt not found!")
    return jokes

# Show a random joke setup
def tell_joke():
    global current_joke
    current_joke = random.choice(jokes)
    setup_label.config(text=current_joke[0])
    punch_label.config(text="")
    show_btn.config(state="normal")

# Reveal the punchline
def show_punchline():
    punch_label.config(text=current_joke[1])
    show_btn.config(state="disabled")

# Quit the program
def quit_app():
    root.destroy()

# Main GUI setup
root = tk.Tk()
root.title("Alexa Joke Teller")
root.geometry("500x300")

jokes = load_jokes('C:\\Users\\asus\\OneDrive\\Desktop\\Advanced Programming\\Assessment 1\\randomjokes.txt')
current_joke = None

title = tk.Label(root, text="😂 Alexa Joke Teller 😂", font=("Arial", 16))
title.pack(pady=10)

setup_label = tk.Label(root, text="Click 'New Joke' to begin!", wraplength=450, font=("Arial", 12))
setup_label.pack(pady=20)

punch_label = tk.Label(root, text="", wraplength=450, font=("Arial", 12, "italic"), fg="blue")
punch_label.pack(pady=10)

btn_frame = tk.Frame(root)
btn_frame.pack(pady=20)

new_btn = tk.Button(btn_frame, text="New Joke", width=12, command=tell_joke)
new_btn.grid(row=0, column=0, padx=5)

show_btn = tk.Button(btn_frame, text="Show Punchline", width=15, command=show_punchline, state="disabled")
show_btn.grid(row=0, column=1, padx=5)

quit_btn = tk.Button(btn_frame, text="Quit", width=10, command=quit_app)
quit_btn.grid(row=0, column=2, padx=5)

root.mainloop()