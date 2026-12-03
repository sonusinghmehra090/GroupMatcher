# GroupMatcher

A Python-based smart team formation system that helps organise students into balanced groups using their technical skills, strengths, interests, and preferences.

GroupMatcher is designed to make team formation more organised than assigning students randomly. It analyses student information, forms teams, and generates a report that helps review the composition of each team.

## Features

- **Student information handling:** Work with student details such as name, skills, strengths, interests, and preferences.
- **Skill analysis:** Identify the skills represented within a team.
- **Team formation:** Organise students into teams using the available student information.
- **Team validation and scoring:** Review team composition and calculate a balance score.
- **Team reports:** Display team members, unique skills, balance scores, and breakdowns such as skill diversity, strength distribution, and compatibility.
- **CSV report export:** Save team reports in CSV format for future reference.

## Tech Stack

- Python
- CSV file handling
- Python data structures: lists, dictionaries, and sets
- Streamlit

## Data Structure

Student information is represented using dictionaries. A student record can contain fields such as:

```python
student = {
    "name": "Aarav",
    "skills": {"Python", "HTML", "CSS"},
    "strengths": {"Problem Solving"},
    "interests": {"Web Development"},
    "preferences": {"Frontend"}
}
```

The generated teams are organised as a list of teams, where each team contains student dictionaries.

## Team Report

The reporting module can:

- Print numbered teams and their members.
- Display the combined unique skills in each team.
- Show the team's balance score.
- Provide a breakdown of skill diversity, strength distribution, and compatibility.
- Export report data to a CSV file with columns for team, members, skills, and balance score.

## How to Run

1. Make sure Python 3 is installed.
2. Clone or download this repository.
3. Open the project folder in a terminal.
4. make sure the necessary libraries like csv and streamlit is installed
5. Run the main Python file:

```bash
streamlit run groupmatch.py
```

> If your main file has a different name, replace `groupmatch.py` with that filename.

## Project Purpose

This project demonstrates how basic Python concepts can be used to solve a practical problem. It makes use of functions, loops, conditional statements, lists, dictionaries, sets, sorting, and CSV file handling.

## Future Improvements

- Add a simple graphical interface.
- Improve team allocation rules and scoring.
- Add more detailed team analytics.
- Support larger student datasets.

---

**GroupMatcher** — Building balanced teams through skills, strengths, and shared interests.
