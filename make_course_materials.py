"""
make_course_materials.py - creates the course materials the RAG system answers from.

3 courses x 4 file types:
    syllabus.pdf        -> course info, grading, policies          (PDF)
    lecture_notes.docx  -> one heading per lecture + explanations  (DOCX)
    schedule.csv        -> week-by-week topics and deadlines       (CSV)
    faq.txt             -> common student questions and answers    (TXT)

Run once:  python make_course_materials.py   -> files appear in data/courses/<COURSE>/
"""
import csv
import json
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

OUT = Path("data/courses")

COURSES = {
    # ------------------------------------------------------------------ PY101
    "PY101": {
        "title": "Introduction to Python Programming",
        "syllabus": [
            ("Course Information",
             "PY101 Introduction to Python Programming is a 12-week beginner course. "
             "Instructor: Dr. Mona Saleh. Teaching assistant: Omar Fathy. "
             "Lectures are held every Sunday and Tuesday from 10:00 to 12:00 in Lab 3. "
             "Office hours are on Wednesdays from 13:00 to 15:00, or by email appointment."),
            ("Course Description",
             "The course teaches programming from zero using Python 3. Students learn variables, "
             "data types, conditions, loops, functions, lists, dictionaries, file handling, error "
             "handling and an introduction to object-oriented programming. No previous programming "
             "experience is required."),
            ("Learning Outcomes",
             "By the end of the course students will be able to write clean Python scripts, break a "
             "problem into functions, read and write text and CSV files, handle errors with try/except, "
             "and design simple classes with attributes and methods."),
            ("Required Software",
             "Students must install Python 3.11 or newer and Visual Studio Code with the Python "
             "extension. Jupyter Notebook is optional. All lab exercises are submitted as .py files."),
            ("Grading",
             "Weekly lab exercises: 20%. Two programming assignments: 30% (15% each). "
             "Midterm exam: 20%. Final project: 30%. The passing grade is 60%."),
            ("Late Submission Policy",
             "Late work loses 10% of its grade for each day it is late, up to a maximum of 3 days. "
             "After 3 days the submission receives zero. Each student has one free 48-hour extension "
             "that can be used once during the term by emailing the TA before the deadline."),
            ("Academic Integrity",
             "Students may discuss ideas but must write their own code. Copying code from classmates "
             "or submitting AI-generated code without understanding it is plagiarism. A first offence "
             "gives zero on the assignment; a second offence is reported to the faculty."),
            ("Attendance",
             "Attendance is taken in every lab. Missing more than 4 labs without an accepted excuse "
             "means the student cannot sit the final exam."),
        ],
        "lectures": [
            ("Lecture 1: Variables and Data Types",
             "A variable is a name that points to a value stored in memory. Python creates the variable "
             "the first time you assign to it, for example age = 21. The main built-in types are int for "
             "whole numbers, float for decimals, str for text and bool for True or False. The type() "
             "function shows the type of any value. Python is dynamically typed, which means the same "
             "variable can later point to a value of a different type."),
            ("Lecture 2: Conditions",
             "An if statement runs a block of code only when a condition is True. elif adds extra "
             "conditions and else catches everything that did not match. Comparison operators are ==, "
             "!=, <, >, <= and >=. Logical operators and, or and not combine conditions. Indentation of "
             "four spaces defines which lines belong to the block."),
            ("Lecture 3: Loops",
             "A for loop repeats code once for every item in a sequence such as a list, a string or "
             "range(n). A while loop repeats as long as its condition stays True, so the programmer must "
             "make sure the condition eventually becomes False, otherwise the loop never ends (an "
             "infinite loop). break exits a loop early and continue skips to the next iteration."),
            ("Lecture 4: Functions",
             "A function is a named, reusable block of code defined with def. Parameters are the names "
             "listed in the definition; arguments are the actual values passed when calling it. return "
             "sends a value back to the caller; a function without return gives None. Default parameter "
             "values make arguments optional. Variables created inside a function are local and disappear "
             "when the function ends."),
            ("Lecture 5: Lists and Dictionaries",
             "A list is an ordered, changeable collection written with square brackets, for example "
             "scores = [90, 75, 88]. Items are accessed by index starting at 0. A tuple is like a list "
             "but cannot be changed after creation. A dictionary stores key-value pairs in curly braces, "
             "for example student = {'name': 'Ali', 'grade': 90}, and values are looked up by key, not by "
             "position. Use a list when order matters and a dictionary when you need fast lookup by name."),
            ("Lecture 6: Files and Error Handling",
             "Files are opened with open(path, mode); mode 'r' reads, 'w' overwrites and 'a' appends. "
             "The with statement closes the file automatically. Errors that happen while the program runs "
             "are called exceptions. try/except catches an exception so the program can react instead of "
             "crashing, for example catching ValueError when converting user input to int. finally runs "
             "whether an error happened or not."),
            ("Lecture 7: Object-Oriented Programming",
             "A class is a blueprint and an object is one instance built from it. The __init__ method runs "
             "when an object is created and sets its attributes using self. Methods are functions defined "
             "inside a class. Inheritance lets a child class reuse and extend the code of a parent class."),
        ],
        "schedule": [
            (1, "Setup and first program", "Chapter 1", "Lab 1", "2026-09-27"),
            (2, "Variables and data types", "Chapter 2", "Lab 2", "2026-10-04"),
            (3, "Conditions", "Chapter 3", "Lab 3", "2026-10-11"),
            (4, "Loops", "Chapter 4", "Assignment 1 released", "2026-10-18"),
            (5, "Functions", "Chapter 5", "Assignment 1 due", "2026-10-25"),
            (6, "Lists, tuples and dictionaries", "Chapter 6", "Lab 6", "2026-11-01"),
            (7, "Midterm exam", "Chapters 1-6", "Midterm exam (Lab 3, 10:00)", "2026-11-08"),
            (8, "Files", "Chapter 7", "Lab 8", "2026-11-15"),
            (9, "Error handling", "Chapter 8", "Assignment 2 due", "2026-11-22"),
            (10, "Object-oriented programming", "Chapter 9", "Final project proposal due", "2026-11-29"),
            (11, "Project work", "-", "Project check-in with TA", "2026-12-06"),
            (12, "Final project presentations", "-", "Final project due", "2026-12-13"),
        ],
        "faq": [
            ("Do I need programming experience before PY101?",
             "No. PY101 starts from zero and assumes no prior programming knowledge."),
            ("Which Python version should I install?",
             "Install Python 3.11 or newer. Older versions may not run the lab files."),
            ("Can I work in a team on the final project?",
             "Yes, teams of up to 2 students are allowed for the final project. Assignments are individual."),
            ("What happens if I miss the midterm?",
             "With a medical certificate or accepted excuse submitted within 3 days, you can sit a make-up "
             "midterm in week 9. Without an excuse the midterm grade is zero."),
            ("How do I submit labs?",
             "Upload your .py file to the course page on the learning platform before 23:59 on the due date."),
            ("Is the midterm open book?",
             "No. The PY101 midterm is closed book, but you may bring one handwritten A4 cheat sheet."),
        ],
    },
    # ------------------------------------------------------------------ DA201
    "DA201": {
        "title": "Data Analysis with Pandas",
        "syllabus": [
            ("Course Information",
             "DA201 Data Analysis with Pandas is a 10-week intermediate course. Instructor: Eng. Karim "
             "Adel. Teaching assistant: Salma Nabil. Sessions run every Monday from 18:00 to 21:00 online "
             "on Zoom. Office hours are on Thursdays from 19:00 to 20:00 on Zoom."),
            ("Prerequisites",
             "Students must have passed PY101 Introduction to Python Programming or show equivalent "
             "Python knowledge (functions, lists, dictionaries)."),
            ("Course Description",
             "The course covers loading data with pandas, inspecting and cleaning it, handling missing "
             "values and duplicates, filtering, grouping and aggregating, merging tables, working with "
             "dates and building charts with matplotlib and seaborn. Every topic is practised on real "
             "datasets in Jupyter notebooks."),
            ("Grading",
             "Weekly notebooks: 25%. Quizzes: 15%. Data-cleaning case study: 20%. Final capstone "
             "analysis report: 40%. There is no written final exam in DA201."),
            ("Late Submission Policy",
             "DA201 does not accept late notebooks: a notebook submitted after the Sunday 23:59 deadline "
             "gets zero. The capstone report may be submitted up to 2 days late with a 15% penalty per day."),
            ("Capstone Project",
             "Each student chooses a public dataset, cleans it, answers at least five business questions "
             "with pandas and charts, and writes a 6-10 page report with an executive summary. The capstone "
             "is individual."),
            ("Tools",
             "Anaconda distribution with Jupyter Notebook, pandas 2.x, numpy, matplotlib and seaborn."),
        ],
        "lectures": [
            ("Session 1: Series and DataFrames",
             "A pandas Series is a one-dimensional labelled array, like a single column. A DataFrame is a "
             "two-dimensional table made of several Series that share the same index. pd.read_csv() loads "
             "a CSV file into a DataFrame. head(), info(), describe() and shape are the first commands to run "
             "on any new dataset to understand its size, column types and basic statistics."),
            ("Session 2: Selecting and Filtering",
             "loc selects rows and columns by label, while iloc selects them by integer position. Boolean "
             "filtering keeps rows where a condition is True, for example df[df['price'] > 100]. Several "
             "conditions are combined with & (and) and | (or), and each condition must be wrapped in "
             "parentheses."),
            ("Session 3: Missing Values and Duplicates",
             "isna().sum() counts missing values per column. dropna() removes rows with missing values and "
             "fillna() replaces them, for example with the median for numeric columns or the mode for "
             "categorical columns. Dropping is fine when few rows are affected; filling is better when many "
             "rows would be lost. duplicated() finds repeated rows and drop_duplicates() removes them."),
            ("Session 4: GroupBy and Aggregation",
             "groupby() splits the data into groups by one or more columns, applies a function such as "
             "mean, sum or count to each group, and combines the results. agg() applies several functions "
             "at once. pivot_table() builds a spreadsheet-style summary with rows, columns and an "
             "aggregation function."),
            ("Session 5: Merging and Joining",
             "pd.merge() combines two DataFrames on a shared key column. An inner join keeps only keys found "
             "in both tables, a left join keeps every row of the left table, and an outer join keeps all "
             "keys from both. pd.concat() stacks DataFrames on top of each other or side by side."),
            ("Session 6: Dates and Time Series",
             "pd.to_datetime() converts text into real dates. The .dt accessor extracts parts such as "
             ".dt.year, .dt.month and .dt.day_name(). resample() groups time series data into periods, for "
             "example monthly totals with resample('M').sum()."),
            ("Session 7: Visualization",
             "Use a histogram to see the distribution of one numeric column, a bar chart to compare "
             "categories, a line chart to show change over time and a scatter plot to see the relationship "
             "between two numeric columns. Every chart needs a title and labelled axes."),
        ],
        "schedule": [
            (1, "Series and DataFrames", "Notes 1", "Notebook 1", "2026-10-04"),
            (2, "Selecting and filtering", "Notes 2", "Notebook 2 + Quiz 1", "2026-10-11"),
            (3, "Missing values and duplicates", "Notes 3", "Notebook 3", "2026-10-18"),
            (4, "GroupBy and aggregation", "Notes 4", "Notebook 4 + Quiz 2", "2026-10-25"),
            (5, "Merging and joining", "Notes 5", "Data-cleaning case study due", "2026-11-01"),
            (6, "Dates and time series", "Notes 6", "Notebook 6 + Quiz 3", "2026-11-08"),
            (7, "Visualization", "Notes 7", "Notebook 7", "2026-11-15"),
            (8, "Capstone dataset approval", "-", "Capstone proposal due", "2026-11-22"),
            (9, "Capstone work session", "-", "Capstone draft check", "2026-11-29"),
            (10, "Capstone presentations", "-", "Capstone report due", "2026-12-06"),
        ],
        "faq": [
            ("Is there a final exam in DA201?",
             "No. DA201 has no written final exam; the final capstone report is worth 40% of the grade."),
            ("Can I use Google Colab instead of Anaconda?",
             "Yes, Google Colab is accepted as long as you download and submit the .ipynb file."),
            ("Are sessions recorded?",
             "Yes. Every Zoom session is recorded and uploaded to the course page within 24 hours."),
            ("What should I do if my dataset is too large?",
             "Work on a random sample with df.sample(n=50000, random_state=42) while developing, then run "
             "the final notebook on the full data."),
            ("Can I do the capstone in a team?",
             "No. The DA201 capstone is individual."),
        ],
    },
    # ------------------------------------------------------------------ ML301
    "ML301": {
        "title": "Machine Learning Fundamentals",
        "syllabus": [
            ("Course Information",
             "ML301 Machine Learning Fundamentals is a 12-week course. Instructor: Dr. Hany Mostafa. "
             "Teaching assistant: Nour Ibrahim. Lectures are on Saturdays from 14:00 to 17:00 in Hall B. "
             "Office hours are on Mondays from 12:00 to 14:00 in Room 214."),
            ("Prerequisites",
             "DA201 Data Analysis with Pandas, plus basic statistics (mean, variance, probability)."),
            ("Course Description",
             "The course introduces supervised and unsupervised learning with scikit-learn: train/test "
             "splitting, linear and logistic regression, decision trees, random forests, k-nearest "
             "neighbours, k-means clustering, model evaluation, cross-validation, feature engineering and "
             "pipelines."),
            ("Grading",
             "Four lab assignments: 20% (5% each). Midterm exam: 25%. Kaggle-style competition: 15%. "
             "Final exam: 40%. Students must score at least 40% on the final exam to pass the course."),
            ("Late Submission Policy",
             "Lab assignments submitted late lose 20% per day and are not accepted after 2 days. The "
             "competition leaderboard closes at the deadline and late entries are not ranked."),
            ("Exams",
             "The midterm exam is in week 6 and covers weeks 1-5. The final exam is in week 12 and is "
             "comprehensive. Both exams are closed book; a basic calculator is allowed."),
            ("Academic Integrity",
             "Sharing notebooks or exam answers is forbidden. Code taken from online sources must be cited "
             "in a comment. Violations result in zero for the assessment and a report to the department."),
        ],
        "lectures": [
            ("Lecture 1: What is Machine Learning",
             "Machine learning builds models that learn patterns from data instead of following hand-written "
             "rules. In supervised learning every training example has a known label, and the model learns to "
             "predict that label: regression predicts a number and classification predicts a category. In "
             "unsupervised learning there are no labels and the goal is to find structure, such as clusters."),
            ("Lecture 2: Train/Test Split",
             "The data is split into a training set used to fit the model and a test set kept aside to "
             "estimate performance on unseen data. A common split is 80% train and 20% test. For "
             "classification, stratify=y keeps the class proportions the same in both sets. random_state "
             "makes the split reproducible."),
            ("Lecture 3: Overfitting and Underfitting",
             "Overfitting happens when a model memorises the training data, including its noise, so it "
             "scores very well on training data but poorly on test data. Underfitting happens when the model "
             "is too simple to capture the pattern, so it scores poorly on both. The bias-variance tradeoff "
             "describes this balance. Remedies for overfitting include more data, simpler models, "
             "regularisation and limiting tree depth."),
            ("Lecture 4: Linear and Logistic Regression",
             "Linear regression fits a straight line (or plane) that predicts a continuous value by "
             "minimising the mean squared error. Logistic regression is used for classification: it passes a "
             "linear combination of features through the sigmoid function to output a probability between 0 "
             "and 1, and a threshold (usually 0.5) turns it into a class."),
            ("Lecture 5: Decision Trees and Random Forests",
             "A decision tree splits the data with yes/no questions on features, choosing splits that make "
             "the groups as pure as possible (measured with Gini impurity or entropy). A random forest trains "
             "many trees on random samples of rows and features and averages their votes, which reduces "
             "overfitting compared with a single tree."),
            ("Lecture 6: Evaluation Metrics",
             "Accuracy is the share of correct predictions but can be misleading on imbalanced data. "
             "Precision is the share of predicted positives that are truly positive. Recall is the share of "
             "actual positives that the model found. F1 is the harmonic mean of precision and recall. A "
             "confusion matrix shows true positives, false positives, true negatives and false negatives. "
             "For regression use MAE, RMSE and R squared."),
            ("Lecture 7: Cross-Validation",
             "k-fold cross-validation splits the training data into k folds, trains on k-1 folds and "
             "validates on the remaining fold, repeating k times. The average score is a more reliable "
             "estimate than a single split. cross_val_score in scikit-learn does this in one line; 5 folds "
             "is a common choice."),
            ("Lecture 8: Pipelines and Feature Scaling",
             "StandardScaler rescales numeric features to mean 0 and standard deviation 1, which matters for "
             "distance-based models such as k-nearest neighbours and for regularised linear models. "
             "OneHotEncoder turns categories into 0/1 columns. A Pipeline chains preprocessing and the model "
             "so the scaler is fitted only on training data, preventing data leakage."),
        ],
        "schedule": [
            (1, "What is machine learning", "Ch. 1", "-", "2026-09-26"),
            (2, "Train/test split", "Ch. 2", "Lab 1 released", "2026-10-03"),
            (3, "Overfitting and underfitting", "Ch. 3", "Lab 1 due", "2026-10-10"),
            (4, "Linear and logistic regression", "Ch. 4", "Lab 2 released", "2026-10-17"),
            (5, "Decision trees and random forests", "Ch. 6", "Lab 2 due", "2026-10-24"),
            (6, "Midterm exam", "Ch. 1-6", "Midterm exam (Hall B, 14:00)", "2026-10-31"),
            (7, "Evaluation metrics", "Ch. 3", "Lab 3 released", "2026-11-07"),
            (8, "Cross-validation", "Ch. 2", "Lab 3 due", "2026-11-14"),
            (9, "Pipelines and feature scaling", "Ch. 2", "Competition opens", "2026-11-21"),
            (10, "k-means clustering", "Ch. 9", "Lab 4 due", "2026-11-28"),
            (11, "Review", "-", "Competition closes", "2026-12-05"),
            (12, "Final exam", "All chapters", "Final exam (Hall B, 14:00)", "2026-12-12"),
        ],
        "faq": [
            ("Which textbook does ML301 use?",
             "Hands-On Machine Learning with Scikit-Learn, Keras and TensorFlow by Aurelien Geron. Chapter "
             "numbers in the schedule refer to this book."),
            ("Can I use deep learning in the competition?",
             "No. The ML301 competition is limited to scikit-learn models so that everyone competes on "
             "feature engineering and evaluation."),
            ("What is the minimum score needed on the final exam?",
             "You need at least 40% on the ML301 final exam to pass, regardless of your other grades."),
            ("Is a calculator allowed in exams?",
             "Yes, a basic non-programmable calculator is allowed in both ML301 exams."),
            ("Where do I submit labs?",
             "Submit the executed .ipynb notebook on the course page; notebooks without outputs are not graded."),
        ],
    },
}


def make_pdf(path, code, info):
    styles = getSampleStyleSheet()
    story = [Paragraph(f"{code} - {info['title']}", styles["Title"]),
             Paragraph("Course Syllabus - Fall 2026", styles["Heading2"]), Spacer(1, 12)]
    for i, (heading, text) in enumerate(info["syllabus"]):
        story += [Paragraph(heading, styles["Heading2"]), Paragraph(text, styles["BodyText"]), Spacer(1, 10)]
        if i == 3:
            story.append(PageBreak())                      # makes a multi-page PDF (tests page metadata)

    def footer(canvas, doc):                               # a repeated footer = noise the cleaner must remove
        canvas.setFont("Helvetica", 8)
        canvas.drawString(40, 25, f"{code} Syllabus | Page {doc.page}")

    SimpleDocTemplate(str(path), pagesize=A4).build(story, onFirstPage=footer, onLaterPages=footer)


def make_docx(path, code, info):
    doc = Document()
    doc.add_heading(f"{code} - {info['title']}: Lecture Notes", level=0)
    for heading, text in info["lectures"]:
        doc.add_heading(heading, level=1)
        doc.add_paragraph(text)
    doc.save(path)


def make_csv(path, info):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["week", "topic", "reading", "deliverable", "date"])
        w.writerows(info["schedule"])


def make_txt(path, code, info):
    lines = [f"{code} {info['title']} - Frequently Asked Questions", ""]
    for q, a in info["faq"]:
        lines += [f"Q: {q}", f"A: {a}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    for code, info in COURSES.items():
        folder = OUT / code
        folder.mkdir(parents=True, exist_ok=True)
        make_pdf(folder / "syllabus.pdf", code, info)
        make_docx(folder / "lecture_notes.docx", code, info)
        make_csv(folder / "schedule.csv", info)
        make_txt(folder / "faq.txt", code, info)
        print(code, "->", sorted(p.name for p in folder.iterdir()))
    # course code -> full title, used to label every chunk
    (OUT / "courses.json").write_text(json.dumps({c: i["title"] for c, i in COURSES.items()}, indent=2))
