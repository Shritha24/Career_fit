import os
import pandas as pd
from pathlib import Path

TEMPLATES_DIR = Path("templates")
TEMPLATES_DIR.mkdir(exist_ok=True)

TRAITS_LIST = [
    "Communication",
    "Leadership",
    "Teamwork",
    "Problem Solving",
    "Analytical Thinking",
    "Decision Making",
    "Adaptability",
    "Creativity",
    "Time Management",
    "Learning Orientation",
    "Risk Orientation",
    "Work Style",
    "Workplace Behaviour"
]

def save_csv_and_xlsx(df: pd.DataFrame, base_name: str):
    csv_path = TEMPLATES_DIR / f"{base_name}.csv"
    xlsx_path = TEMPLATES_DIR / f"{base_name}.xlsx"
    df.to_csv(csv_path, index=False)
    df.to_excel(xlsx_path, index=False)
    print(f"Saved: {csv_path.name} & {xlsx_path.name}")

# 1. Student Master
df_student_master_template = pd.DataFrame(columns=[
    "USN", "Name", "Email", "Phone", "Branch", "Department", "Gender", "Semester", "Section", "CGPA", "College Code"
])
save_csv_and_xlsx(df_student_master_template, "student_master_template")
save_csv_and_xlsx(df_student_master_template, "student_upload_template")

sample_students = [
    {"USN": "1RV21CS001", "Name": "Aarav Sharma", "Email": "aarav.sharma@example.edu", "Phone": "9876543210", "Branch": "Computer Science & Engineering", "Department": "Computer Science", "Gender": "Male", "Semester": 6, "Section": "A", "CGPA": 8.75, "College Code": "RVCE"},
    {"USN": "1RV21CS002", "Name": "Ananya Rao", "Email": "ananya.rao@example.edu", "Phone": "9876543211", "Branch": "Computer Science & Engineering", "Department": "Computer Science", "Gender": "Female", "Semester": 6, "Section": "A", "CGPA": 9.12, "College Code": "RVCE"},
    {"USN": "1RV21IS001", "Name": "Rohan Patel", "Email": "rohan.patel@example.edu", "Phone": "9876543212", "Branch": "Information Science", "Department": "Information Science", "Gender": "Male", "Semester": 6, "Section": "B", "CGPA": 7.85, "College Code": "RVCE"},
    {"USN": "1RV21EC001", "Name": "Pooja Hegde", "Email": "pooja.hegde@example.edu", "Phone": "9876543213", "Branch": "Electronics & Communication", "Department": "ECE", "Gender": "Female", "Semester": 6, "Section": "A", "CGPA": 8.45, "College Code": "RVCE"},
    {"USN": "1RV21ME001", "Name": "Vikram Singh", "Email": "vikram.singh@example.edu", "Phone": "9876543214", "Branch": "Mechanical Engineering", "Department": "Mechanical", "Gender": "Male", "Semester": 6, "Section": "C", "CGPA": 7.40, "College Code": "RVCE"},
]
df_student_master_sample = pd.DataFrame(sample_students)
save_csv_and_xlsx(df_student_master_sample, "student_master_sample")
save_csv_and_xlsx(df_student_master_sample, "student_upload_sample")

# 2. Assessment Question Paper
df_question_template = pd.DataFrame(columns=[
    "Question Number", "Section", "Topic", "Question Text", "Option A", "Option B", "Option C", "Option D", "Correct Answer", "Marks", "Explanation"
])
save_csv_and_xlsx(df_question_template, "assessment_question_template")

sample_questions = [
    {
        "Question Number": 1, "Section": "Technical", "Topic": "Data Structures",
        "Question Text": "What is the worst-case time complexity of searching an element in an unbalanced Binary Search Tree?",
        "Option A": "O(1)", "Option B": "O(log n)", "Option C": "O(n)", "Option D": "O(n log n)",
        "Correct Answer": "C", "Marks": 1.0, "Explanation": "In worst case (skewed tree), BST degrades to a linked list with O(n) search."
    },
    {
        "Question Number": 2, "Section": "Technical", "Topic": "Algorithms",
        "Question Text": "Which sorting algorithm achieves stable O(n log n) performance regardless of input distribution?",
        "Option A": "Quick Sort", "Option B": "Merge Sort", "Option C": "Heap Sort", "Option D": "Selection Sort",
        "Correct Answer": "B", "Marks": 1.0, "Explanation": "Merge sort guarantees O(n log n) worst-case time complexity and is stable."
    },
    {
        "Question Number": 3, "Section": "Aptitude", "Topic": "Quantitative Aptitude",
        "Question Text": "A train running at 72 km/hr crosses a platform 200 m long in 20 seconds. What is the length of the train?",
        "Option A": "150 m", "Option B": "200 m", "Option C": "250 m", "Option D": "300 m",
        "Correct Answer": "B", "Marks": 1.0, "Explanation": "Speed = 72 * (5/18) = 20 m/s. Total distance = 20 * 20 = 400 m. Train length = 400 - 200 = 200 m."
    },
    {
        "Question Number": 4, "Section": "Verbal", "Topic": "Reading Comprehension",
        "Question Text": "Identify the synonym for the word 'METICULOUS':",
        "Option A": "Careless", "Option B": "Painstaking", "Option C": "Hasty", "Option D": "Indifferent",
        "Correct Answer": "B", "Marks": 1.0, "Explanation": "Meticulous means showing great attention to detail; painstaking."
    }
]
df_question_sample = pd.DataFrame(sample_questions)
save_csv_and_xlsx(df_question_sample, "assessment_question_sample")

# 3. Master Answer Key
df_answer_key_template = pd.DataFrame(columns=["Question Number", "Correct Answer", "Section", "Marks"])
save_csv_and_xlsx(df_answer_key_template, "answer_key_template")

sample_ak = [
    {"Question Number": 1, "Correct Answer": "C", "Section": "Technical", "Marks": 1.0},
    {"Question Number": 2, "Correct Answer": "B", "Section": "Technical", "Marks": 1.0},
    {"Question Number": 3, "Correct Answer": "B", "Section": "Aptitude", "Marks": 1.0},
    {"Question Number": 4, "Correct Answer": "B", "Section": "Verbal", "Marks": 1.0}
]
df_answer_key_sample = pd.DataFrame(sample_ak)
save_csv_and_xlsx(df_answer_key_sample, "answer_key_sample")

# 4. Student Assessment Responses
df_student_response_template = pd.DataFrame(columns=["USN", "Q1", "Q2", "Q3", "Q4", "Q5"])
save_csv_and_xlsx(df_student_response_template, "student_response_template")

sample_responses = [
    {"USN": "1RV21CS001", "Q1": "C", "Q2": "B", "Q3": "B", "Q4": "B", "Q5": "A"},
    {"USN": "1RV21CS002", "Q1": "C", "Q2": "B", "Q3": "A", "Q4": "B", "Q5": "C"},
    {"USN": "1RV21IS001", "Q1": "A", "Q2": "B", "Q3": "B", "Q4": "C", "Q5": "A"},
    {"USN": "1RV21EC001", "Q1": "C", "Q2": "D", "Q3": "B", "Q4": "B", "Q5": "B"},
    {"USN": "1RV21ME001", "Q1": "B", "Q2": "B", "Q3": "C", "Q4": "A", "Q5": "D"},
]
df_student_response_sample = pd.DataFrame(sample_responses)
save_csv_and_xlsx(df_student_response_sample, "student_response_sample")

# 5. Psychometric Response Template & Sample (13 Canonical Traits Matrix + Raw format)
df_psy_resp_template = pd.DataFrame(columns=["USN", "Student Name"] + TRAITS_LIST)
save_csv_and_xlsx(df_psy_resp_template, "psychometric_response_template")

sample_psy_scores = [
    {"USN": "1RV21CS001", "Student Name": "Aarav Sharma", "Communication": 85.0, "Leadership": 80.0, "Teamwork": 90.0, "Problem Solving": 88.0, "Analytical Thinking": 92.0, "Decision Making": 75.0, "Adaptability": 82.0, "Creativity": 78.0, "Time Management": 84.0, "Learning Orientation": 95.0, "Risk Orientation": 65.0, "Work Style": 80.0, "Workplace Behaviour": 86.0},
    {"USN": "1RV21CS002", "Student Name": "Ananya Rao", "Communication": 92.0, "Leadership": 88.0, "Teamwork": 85.0, "Problem Solving": 90.0, "Analytical Thinking": 89.0, "Decision Making": 84.0, "Adaptability": 86.0, "Creativity": 82.0, "Time Management": 90.0, "Learning Orientation": 91.0, "Risk Orientation": 70.0, "Work Style": 88.0, "Workplace Behaviour": 92.0},
    {"USN": "1RV21IS001", "Student Name": "Rohan Patel", "Communication": 72.0, "Leadership": 68.0, "Teamwork": 75.0, "Problem Solving": 78.0, "Analytical Thinking": 76.0, "Decision Making": 70.0, "Adaptability": 74.0, "Creativity": 70.0, "Time Management": 72.0, "Learning Orientation": 80.0, "Risk Orientation": 60.0, "Work Style": 75.0, "Workplace Behaviour": 78.0},
    {"USN": "1RV21EC001", "Student Name": "Pooja Hegde", "Communication": 88.0, "Leadership": 82.0, "Teamwork": 86.0, "Problem Solving": 84.0, "Analytical Thinking": 82.0, "Decision Making": 80.0, "Adaptability": 88.0, "Creativity": 85.0, "Time Management": 86.0, "Learning Orientation": 89.0, "Risk Orientation": 68.0, "Work Style": 84.0, "Workplace Behaviour": 88.0},
    {"USN": "1RV21ME001", "Student Name": "Vikram Singh", "Communication": 68.0, "Leadership": 72.0, "Teamwork": 80.0, "Problem Solving": 74.0, "Analytical Thinking": 70.0, "Decision Making": 72.0, "Adaptability": 70.0, "Creativity": 65.0, "Time Management": 70.0, "Learning Orientation": 75.0, "Risk Orientation": 62.0, "Work Style": 72.0, "Workplace Behaviour": 76.0},
]
df_psy_resp_sample = pd.DataFrame(sample_psy_scores)
save_csv_and_xlsx(df_psy_resp_sample, "psychometric_response_sample")

# 6. Psychometric Question Template & Sample
df_psy_question_template = pd.DataFrame(columns=[
    "Question Number", "Scenario", "Question Text",
    "Option A Text", "Option A Traits",
    "Option B Text", "Option B Traits",
    "Option C Text", "Option C Traits",
    "Option D Text", "Option D Traits"
])
save_csv_and_xlsx(df_psy_question_template, "psychometric_question_template")

sample_psy_questions = [
    {
        "Question Number": 1,
        "Scenario": "You are leading a project with a tight deadline and one teammate falls ill.",
        "Question Text": "How do you manage the workload redistribution?",
        "Option A Text": "Reassign critical tasks to top performers and step in personally.", "Option A Traits": "Leadership:4, Problem Solving:3",
        "Option B Text": "Call an emergency standup and ask the team to self-distribute.", "Option B Traits": "Teamwork:4, Communication:3",
        "Option C Text": "Renegotiate delivery timelines with the client immediately.", "Option C Traits": "Decision Making:4, Risk Orientation:3",
        "Option D Text": "Work extra hours alone to complete the remaining tasks.", "Option D Traits": "Work Style:4, Time Management:3"
    },
    {
        "Question Number": 2,
        "Scenario": "A new framework is introduced halfway through the development sprint.",
        "Question Text": "What is your immediate response?",
        "Option A Text": "Spend the weekend learning documentation and building a proof of concept.", "Option A Traits": "Learning Orientation:4, Adaptability:4",
        "Option B Text": "Analyze if the adoption cost justifies the expected speed gains.", "Option B Traits": "Analytical Thinking:4, Decision Making:3",
        "Option C Text": "Propose sticking to the existing framework until the sprint ends.", "Option C Traits": "Risk Orientation:2, Time Management:4",
        "Option D Text": "Organize a group learning workshop for the entire team.", "Option D Traits": "Communication:4, Leadership:3"
    }
]
df_psy_question_sample = pd.DataFrame(sample_psy_questions)
save_csv_and_xlsx(df_psy_question_sample, "psychometric_question_sample")

# 7. Psychometric Mapping Template & Sample
df_psy_mapping_template = pd.DataFrame(columns=[
    "Question Number", "Option Key", "Trait", "Score Weight"
])
save_csv_and_xlsx(df_psy_mapping_template, "psychometric_mapping_template")

sample_psy_mapping = [
    {"Question Number": 1, "Option Key": "A", "Trait": "Leadership", "Score Weight": 4.0},
    {"Question Number": 1, "Option Key": "A", "Trait": "Problem Solving", "Score Weight": 3.0},
    {"Question Number": 1, "Option Key": "B", "Trait": "Teamwork", "Score Weight": 4.0},
    {"Question Number": 1, "Option Key": "B", "Trait": "Communication", "Score Weight": 3.0},
    {"Question Number": 2, "Option Key": "A", "Trait": "Learning Orientation", "Score Weight": 4.0},
    {"Question Number": 2, "Option Key": "A", "Trait": "Adaptability", "Score Weight": 4.0},
    {"Question Number": 2, "Option Key": "B", "Trait": "Analytical Thinking", "Score Weight": 4.0}
]
df_psy_mapping_sample = pd.DataFrame(sample_psy_mapping)
save_csv_and_xlsx(df_psy_mapping_sample, "psychometric_mapping_sample")

print("\nAll 14 template & sample file sets successfully generated!")
