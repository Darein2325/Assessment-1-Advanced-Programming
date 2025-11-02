import tkinter as tk
from tkinter import messagebox
import random

# -------------------
# Global variables
# -------------------
score = 0
question_count = 0
attempt = 1
current_answer = 0
level = 1

# -------------------
# Functions
# -------------------
def start_quiz(selected_level):
    global level, score, question_count, attempt
    level = selected_level
    score = 0
    question_count = 0
    attempt = 1
    difficulty_frame.pack_forget()
    quiz_frame.pack()
    next_question()

def get_number(level):
    if level == 1:
        return random.randint(1, 9)
    elif level == 2:
        return random.randint(10, 99)
    else:
        return random.randint(1000, 9999)

def get_operation():
    return random.choice(['+','-'])

def next_question():
    global question_count, attempt, current_answer
    if question_count >= 10:
        show_result()
        return
    attempt = 1
    question_count += 1
    n1 = get_number(level)
    n2 = get_number(level)
    op = get_operation()
    current_answer = n1 + n2 if op == '+' else n1 - n2
    question_label.config(text=f"Question {question_count}: {n1} {op} {n2} =")
    answer_entry.delete(0, tk.END)
    score_label.config(text=f"Score: {score}")

def check_answer():
    global score, attempt
    try:
        user_ans = int(answer_entry.get())
    except:
        messagebox.showinfo("Error", "Please enter a number!")
        return

    if user_ans == current_answer:
        if attempt == 1:
            messagebox.showinfo("Correct!", "Yay! Correct! +10 points")
            score += 10
        else:
            messagebox.showinfo("Correct!", "Correct on second try! +5 points")
            score += 5
        next_question()
    else:
        if attempt == 1:
            messagebox.showinfo("Wrong", "Wrong 😢 Try once more")
            attempt = 2
            answer_entry.delete(0, tk.END)
        else:
            messagebox.showinfo("Wrong", f"Wrong again! The answer was {current_answer}")
            next_question()

def show_result():
    quiz_frame.pack_forget()
    grade = ""
    if score >= 90:
        grade = "A+"
    elif score >= 80:
        grade = "A"
    elif score >= 70:
        grade = "B"
    elif score >= 60:
        grade = "C"
    else:
        grade = "F"
    messagebox.showinfo("Quiz Completed", f"Your final score: {score}/100\nGrade: {grade}")
    difficulty_frame.pack()

# -------------------
# GUI Setup
# -------------------
root = tk.Tk()
root.title("Math Quiz")
root.geometry("400x300")

# Welcome Label
welcome_label = tk.Label(root, text="🎯 Welcome to the Math Quiz! 🎯", font=("Arial", 16))
welcome_label.pack(pady=10)

# Difficulty Selection Frame
difficulty_frame = tk.Frame(root)
difficulty_label = tk.Label(difficulty_frame, text="Choose Difficulty Level:", font=("Arial", 12))
difficulty_label.pack(pady=10)

btn_easy = tk.Button(difficulty_frame, text="Easy (1-digit)", width=20, command=lambda: start_quiz(1))
btn_easy.pack(pady=5)
btn_medium = tk.Button(difficulty_frame, text="Moderate (2-digit)", width=20, command=lambda: start_quiz(2))
btn_medium.pack(pady=5)
btn_hard = tk.Button(difficulty_frame, text="Advanced (4-digit)", width=20, command=lambda: start_quiz(3))
btn_hard.pack(pady=5)

difficulty_frame.pack()

# Quiz Frame
quiz_frame = tk.Frame(root)

question_label = tk.Label(quiz_frame, text="", font=("Arial", 14))
question_label.pack(pady=20)

answer_entry = tk.Entry(quiz_frame, font=("Arial", 14))
answer_entry.pack()

submit_btn = tk.Button(quiz_frame, text="Submit Answer", command=check_answer)
submit_btn.pack(pady=10)

score_label = tk.Label(quiz_frame, text=f"Score: {score}", font=("Arial", 12))
score_label.pack(pady=5)

root.mainloop()
