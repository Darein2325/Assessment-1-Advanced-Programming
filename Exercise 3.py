import os
import tkinter as tk
from tkinter import ttk, messagebox

FILE_PATH = os.path.join("C:\\Users\\asus\\OneDrive\\Desktop\\Advanced Programming\\Assessment 1\\studentMarks.txt")

# ------------------ DATA HANDLING ------------------ #
def load_data():
    students = []
    try:
        with open(FILE_PATH, "r") as file:
            lines = [line.strip() for line in file.readlines() if line.strip()]
        for line in lines[1:]:
            code, name, c1, c2, c3, exam = line.split(",")
            c1, c2, c3, exam = int(c1), int(c2), int(c3), int(exam)
            total_coursework = c1 + c2 + c3
            total = total_coursework + exam
            percent = round((total / 160) * 100, 2)
            grade = calc_grade(percent)
            students.append({
                "code": int(code),
                "name": name,
                "coursework": total_coursework,
                "exam": exam,
                "total": total,
                "percent": percent,
                "grade": grade
            })
    except FileNotFoundError:
        messagebox.showerror("Error", "studentMarks.txt not found!")
    return students

def calc_grade(p):
    if p >= 70:
        return "A"
    elif p >= 60:
        return "B"
    elif p >= 50:
        return "C"
    elif p >= 40:
        return "D"
    else:
        return "F"

# ------------------ GUI APP ------------------ #
class StudentApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Manager")
        self.root.geometry("600x400")
        self.root.config(bg="#F0F0F0")

        self.students = load_data()

        # Title
        title = tk.Label(root, text="Student Manager", font=("Arial", 18, "bold"), bg="#F0F0F0")
        title.pack(pady=10)

        # Buttons
        btn_frame = tk.Frame(root, bg="#F0F0F0")
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="View All Student Records", command=self.view_all, width=22).grid(row=0, column=0, padx=5)
        tk.Button(btn_frame, text="Show Highest Score", command=self.show_highest, width=18).grid(row=0, column=1, padx=5)
        tk.Button(btn_frame, text="Show Lowest Score", command=self.show_lowest, width=18).grid(row=0, column=2, padx=5)

        # Individual student
        ind_frame = tk.Frame(root, bg="#F0F0F0")
        ind_frame.pack(pady=10)

        tk.Label(ind_frame, text="View Individual Student Record: ", bg="#F0F0F0").grid(row=0, column=0, padx=5)
        self.student_var = tk.StringVar()
        self.dropdown = ttk.Combobox(ind_frame, textvariable=self.student_var, state="readonly")
        self.dropdown["values"] = [s["name"] for s in self.students]
        self.dropdown.grid(row=0, column=1, padx=5)
        tk.Button(ind_frame, text="View Record", command=self.view_individual, width=12).grid(row=0, column=2, padx=5)

        # Text area for student info
        self.text = tk.Text(root, width=70, height=12)
        self.text.pack(pady=10)

    # ---------- BUTTON FUNCTIONS ---------- #
    def clear_text(self):
        self.text.delete(1.0, tk.END)

    def display_student(self, stu):
        self.clear_text()
        info = (
            f"Name: {stu['name']}\n"
            f"Number: {stu['code']}\n"
            f"Coursework Total: {stu['coursework']}\n"
            f"Exam Mark: {stu['exam']}\n"
            f"Overall Percentage: {stu['percent']:.2f}%\n"
            f"Grade: {stu['grade']}"
        )
        self.text.insert(tk.END, info)

    def view_all(self):
        if not self.students:
            return
        self.clear_text()
        for s in self.students:
            self.text.insert(tk.END, f"{s['name']} | {s['percent']:.2f}% | Grade: {s['grade']}\n")

    def view_individual(self):
        name = self.student_var.get()
        for s in self.students:
            if s["name"] == name:
                self.display_student(s)
                return
        messagebox.showwarning("Warning", "Please select a student.")

    def show_highest(self):
        if not self.students:
            return
        top = max(self.students, key=lambda s: s["total"])
        self.display_student(top)

    def show_lowest(self):
        if not self.students:
            return
        low = min(self.students, key=lambda s: s["total"])
        self.display_student(low)

# ------------------ RUN APP ------------------ #
if __name__ == "__main__":
    root = tk.Tk()
    app = StudentApp(root)
    root.mainloop()
