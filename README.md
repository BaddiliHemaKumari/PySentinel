# 🛡️ PySentinel – Configurable Checks with Classes

## 📌 Project Overview

PySentinel is a Python-based system monitoring tool developed as part of my Week 2 SkillMe Python Internship.

It converts a basic system monitoring script into a modular application using Object-Oriented Programming (OOP). It monitors disk space, folder size, and large files using configurable thresholds stored in a JSON configuration file.

Each monitoring check returns one of three statuses: **OK, WARN, or FAIL**.

## 🎯 Project Objectives

- Monitor available disk space.
- Calculate the size of selected folders.
- Identify large files.
- Use classes and inheritance for modular programming.
- Configure monitoring thresholds using JSON.
- Maintain execution history.
- Generate failure summaries.

## 🛠️ Technologies Used

- Python 3
- Object-Oriented Programming (OOP)
- JSON
- VS Code
- Git and GitHub

## 📂 Project Structure

```text
PySentinel/
│
├── checks.py
├── config.py
├── config.json
├── main.py
└── history.json
```

## ⚙️ Features

### 1. Disk Space Monitoring
Checks available disk space and compares it against configured thresholds.

### 2. Folder Size Monitoring
Calculates the total size of selected folders and checks whether they exceed the configured limit.

### 3. Large File Detection
Scans selected folders and identifies files exceeding configured size thresholds.

### 4. Configurable JSON Settings
Allows users to modify monitoring thresholds through `config.json` without changing Python source code.

### 5. Status Monitoring
Each check returns one of three statuses:

- 🟢 OK – Everything is within the configured limits.
- 🟡 WARN – A warning threshold has been crossed.
- 🔴 FAIL – A failure threshold has been crossed.

### 6. Execution History
Stores monitoring results with timestamps in `history.json` and retains only the latest 50 runs.

### 7. Summary Report
Displays the total number of failures for each monitoring check.

## 🚀 How to Run the Project

**Step 1: Clone the repository**

```bash
git clone https://github.com/BaddiliHemakumari/PySentinel.git
```

**Step 2: Open the project folder**

```bash
cd PySentinel
```

**Step 3: Run the monitoring application**

```bash
python main.py
```

**Step 4: Display the failure summary**

```bash
python main.py --summary
```

## 📊 Sample Output

```text
PySentinel Monitoring Results

[OK] DiskSpaceCheck: 32.5% free disk space

[OK] FolderSizeCheck: All folders within configured limits

[OK] LargeFileCheck: All files within configured limits

Results saved to history.json
```

## 🧪 Testing

The project supports testing of:

- Normal monitoring conditions.
- Configurable threshold changes.
- Warning and failure conditions.
- Invalid folder paths.
- JSON configuration handling.
- Execution history limit of 50 runs.
- Failure summary calculations.

## 🎓 Learning Outcomes

Through this project, I learned:

- Object-Oriented Programming in Python.
- Base classes and subclasses.
- JSON file handling.
- Modular code organization.
- Exception handling.
- System monitoring.
- Git and GitHub version control.

## 👩‍💻 Internship

**Program:** SkillMe Python Internship

**Week:** 2

**Project:** PySentinel – Configurable Checks with Classes

**Developer:** Hema Kumari

## 🔗 GitHub Repository

https://github.com/BaddiliHemakumari/PySentinel

---

**Thank you for visiting my project!**
