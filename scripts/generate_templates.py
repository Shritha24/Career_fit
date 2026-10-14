import os
import pandas as pd
from pathlib import Path

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
os.makedirs(TEMPLATES_DIR, exist_ok=True)

# 1. Student Upload Template & Sample
student_cols = ["name", "usn", "email", "phone", "department", "branch", "semester"]
student_blank = pd.DataFrame(columns=student_cols)
student_sample = pd.DataFrame([
    {
        "name": "Aarav Sharma",
        "usn": "1AB23CS001",
        "email": "aarav@example.com",
        "phone": "9876543210",
        "department": "Computer Science and Engineering",
        "branch": "CSE",
        "semester": 6
    },
    {
        "name": "Priya Patel",
        "usn": "1AB23CS002",
        "email": "priya@example.com",
        "phone": "9876543211",
        "department": "Computer Science and Engineering",
        "branch": "CSE",
        "semester": 6
    },
    {
        "name": "Rohan Verma",
        "usn": "1AB23CS003",
        "email": "rohan@example.com",
        "phone": "9876543212",
        "department": "Information Science and Engineering",
        "branch": "ISE",
        "semester": 6
    }
])

student_blank.to_excel(TEMPLATES_DIR / "student_upload_template.xlsx", index=False)
student_blank.to_csv(TEMPLATES_DIR / "student_upload_template.csv", index=False)
student_sample.to_excel(TEMPLATES_DIR / "student_upload_sample.xlsx", index=False)
student_sample.to_csv(TEMPLATES_DIR / "student_upload_sample.csv", index=False)

# 2. Assessment Question Template & Sample
question_cols = ["section", "question_id", "question", "option_a", "option_b", "option_c", "option_d", "correct_answer", "marks", "topic"]
question_blank = pd.DataFrame(columns=question_cols)
question_sample = pd.DataFrame([
    {
        "section": "Technical",
        "question_id": "TECH001",
        "question": "What is the worst-case time complexity of lookup in a balanced Binary Search Tree (AVL)?",
        "option_a": "O(1)",
        "option_b": "O(log n)",
        "option_c": "O(n)",
        "option_d": "O(n log n)",
        "correct_answer": "B",
        "marks": 1.0,
        "topic": "Data Structures & Algorithms"
    },
    {
        "section": "Technical",
        "question_id": "TECH002",
        "question": "Which SQL clause is used to filter records resulting from an aggregate function like COUNT() or AVG()?",
        "option_a": "WHERE",
        "option_b": "GROUP BY",
        "option_c": "HAVING",
        "option_d": "ORDER BY",
        "correct_answer": "C",
        "marks": 1.0,
        "topic": "Database Management"
    },
    {
        "section": "Aptitude",
        "question_id": "APT001",
        "question": "A train travels at 72 km/h. How many metres does it travel in 15 seconds?",
        "option_a": "250 m",
        "option_b": "300 m",
        "option_c": "350 m",
        "option_d": "400 m",
        "correct_answer": "B",
        "marks": 1.0,
        "topic": "Quantitative Aptitude"
    }
])

question_blank.to_excel(TEMPLATES_DIR / "assessment_question_template.xlsx", index=False)
question_blank.to_csv(TEMPLATES_DIR / "assessment_question_template.csv", index=False)
question_sample.to_excel(TEMPLATES_DIR / "assessment_question_sample.xlsx", index=False)
question_sample.to_csv(TEMPLATES_DIR / "assessment_question_sample.csv", index=False)

# 3. Answer Key Template & Sample
key_cols = ["question_id", "correct_answer", "marks", "section", "topic"]
key_blank = pd.DataFrame(columns=key_cols)
key_sample = pd.DataFrame([
    {"question_id": "TECH001", "correct_answer": "B", "marks": 1.0, "section": "Technical", "topic": "Data Structures & Algorithms"},
    {"question_id": "TECH002", "correct_answer": "C", "marks": 1.0, "section": "Technical", "topic": "Database Management"},
    {"question_id": "APT001", "correct_answer": "B", "marks": 1.0, "section": "Aptitude", "topic": "Quantitative Aptitude"}
])

key_blank.to_excel(TEMPLATES_DIR / "answer_key_template.xlsx", index=False)
key_blank.to_csv(TEMPLATES_DIR / "answer_key_template.csv", index=False)
key_sample.to_excel(TEMPLATES_DIR / "answer_key_sample.xlsx", index=False)
key_sample.to_csv(TEMPLATES_DIR / "answer_key_sample.csv", index=False)

# 4. Student Response Template & Sample
resp_cols = ["usn", "question_id", "answer"]
resp_blank = pd.DataFrame(columns=resp_cols)
resp_sample = pd.DataFrame([
    {"usn": "1AB23CS001", "question_id": "TECH001", "answer": "B"},
    {"usn": "1AB23CS001", "question_id": "TECH002", "answer": "C"},
    {"usn": "1AB23CS001", "question_id": "APT001", "answer": "B"},
    {"usn": "1AB23CS002", "question_id": "TECH001", "answer": "A"},
    {"usn": "1AB23CS002", "question_id": "TECH002", "answer": "C"},
    {"usn": "1AB23CS002", "question_id": "APT001", "answer": "B"}
])

resp_blank.to_excel(TEMPLATES_DIR / "student_response_template.xlsx", index=False)
resp_blank.to_csv(TEMPLATES_DIR / "student_response_template.csv", index=False)
resp_sample.to_excel(TEMPLATES_DIR / "student_response_sample.xlsx", index=False)
resp_sample.to_csv(TEMPLATES_DIR / "student_response_sample.csv", index=False)

# 5. Psychometric Response Template & Sample
psy_resp_cols = ["usn", "question_id", "response"]
psy_resp_blank = pd.DataFrame(columns=psy_resp_cols)
psy_resp_sample = pd.DataFrame([
    {"usn": "1AB23CS001", "question_id": "PSY001", "response": "A"},
    {"usn": "1AB23CS001", "question_id": "PSY002", "response": "B"},
    {"usn": "1AB23CS001", "question_id": "PSY003", "response": "A"},
    {"usn": "1AB23CS002", "question_id": "PSY001", "response": "B"},
    {"usn": "1AB23CS002", "question_id": "PSY002", "response": "A"},
    {"usn": "1AB23CS002", "question_id": "PSY003", "response": "C"}
])

psy_resp_blank.to_excel(TEMPLATES_DIR / "psychometric_response_template.xlsx", index=False)
psy_resp_blank.to_csv(TEMPLATES_DIR / "psychometric_response_template.csv", index=False)
psy_resp_sample.to_excel(TEMPLATES_DIR / "psychometric_response_sample.xlsx", index=False)
psy_resp_sample.to_csv(TEMPLATES_DIR / "psychometric_response_sample.csv", index=False)

print("All 10 template and sample files generated successfully in:", TEMPLATES_DIR)
