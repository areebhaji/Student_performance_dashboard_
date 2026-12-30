import pandas as pd
import matplotlib.pyplot as plt

# Excel file read
df = pd.read_excel("data/students.xlsx")

# Percentage calculate
df["Percentage"] = (df["Math"] + df["Science"] + df["English"]) / 3

# -------------------------
# Bar Chart
# -------------------------

plt.figure(figsize=(8,5))
plt.bar(df["Name"], df["Percentage"])

plt.title("Student Percentage")
plt.xlabel("Student Name")
plt.ylabel("Percentage")

plt.savefig("charts/student_percentage.png")
plt.show()
# -------------------------
# Subject-wise Average
# -------------------------

subjects = ["Math", "Science", "English"]
averages = [
    df["Math"].mean(),
    df["Science"].mean(),
    df["English"].mean()
]

plt.figure(figsize=(6,5))
plt.bar(subjects, averages)

plt.title("Subject Wise Average Marks")
plt.xlabel("Subjects")
plt.ylabel("Average Marks")

plt.savefig("charts/subject_average.png")
plt.show()
# -------------------------
# Grade Distribution Pie Chart
# -------------------------

def calculate_grade(percentage):
    if percentage >= 90:
        return "A+"
    elif percentage >= 80:
        return "A"
    elif percentage >= 70:
        return "B"
    elif percentage >= 60:
        return "C"
    elif percentage >= 50:
        return "D"
    else:
        return "F"

df["Grade"] = df["Percentage"].apply(calculate_grade)

grade_count = df["Grade"].value_counts()

plt.figure(figsize=(6,6))
plt.pie(
    grade_count,
    labels=grade_count.index,
    autopct="%1.1f%%",
    startangle=90
)

plt.title("Grade Distribution")

plt.savefig("charts/grade_distribution.png")
plt.show()