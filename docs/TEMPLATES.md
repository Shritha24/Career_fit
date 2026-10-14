# Batch Data Ingestion Templates

The Operations platform accepts standard formatted CSV or Excel files for batch onboarding. The downloadable templates can be fetched directly from the UI or via `/api/v1/admin/templates/download/{type}`.

---

## 1. Student Roster Template (`students_template.csv`)
Used for registering eligible students into a college cohort.

### Header & Schema
```csv
usn,name,email,department,semester,academic_year
```

### Sample Data
```csv
1AB23CS001,Aarav Sharma,aarav.cs@genesis.edu,Computer Science,6,2025-2026
1AB23EC005,Diya Patel,diya.ec@genesis.edu,Electronics & Communication,6,2025-2026
1AB23ME012,Rohan Kumar,rohan.me@genesis.edu,Mechanical Engineering,6,2025-2026
```

---

## 2. Question Paper Template (`questions_template.csv`)
Used for defining exam questions with options, sections, and domains.

### Header & Schema
```csv
question_number,section,domain,topic,question_text,option_a,option_b,option_c,option_d,correct_answer
```

### Sample Data
```csv
1,technical,Data Structures,Arrays,What is the time complexity of searching an element in an unsorted array?,O(1),O(log n),O(n),O(n^2),C
2,technical,Python,Decorators,Which symbol is used to define a decorator in Python?,&,@,#,$,B
3,verbal,Grammar,Vocabulary,Choose the synonym for METICULOUS:,Careless,Precise,Hasty,Aggressive,B
4,aptitude,Logical Reasoning,Number Series,Find the next number: 2, 6, 12, 20, 30, ?,38,40,42,44,C
```

---

## 3. Answer Key Template (`answer_key_template.csv`)
Used for quick verification and mapping of correct options.

### Header & Schema
```csv
question_number,correct_answer
```

### Sample Data
```csv
1,C
2,B
3,B
4,C
```

---

## 4. Student Response Sheet Template (`student_responses_template.csv`)
Supports both **Wide format** (recommended for OMR/CBT exports) and **Long format**.

### Wide Format (Default)
```csv
usn,Q1,Q2,Q3,Q4,Q5
1AB23CS001,C,B,B,C,A
1AB23EC005,C,A,B,C,B
1AB23ME012,A,B,B,D,C
```

### Long Format
```csv
usn,question_number,selected_option
1AB23CS001,1,C
1AB23CS001,2,B
1AB23CS001,3,B
1AB23CS001,4,C
```
