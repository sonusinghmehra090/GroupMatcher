import contextlib
import csv
import io
import random
import streamlit as st

CSV_FILE = "students.csv"
REPORT_FILE = "team_report.csv"
REQUIRED_COLUMNS = ["name", "skills", "strengths", "interests", "preferences"]
ITERATIONS = 3000  # number of candidate arrangements to compare

# Scoring weights (simple rule-based model)
SKILL_POINTS = 3  # per distinct skill in a team
STRENGTH_POINTS = 4  # per distinct strength in a team
INTEREST_POINTS = 1  # per interest shared by 2+ members
PREFERENCE_POINTS = 5  # per satisfied "want to work with" request
REPEAT_SKILL_PENALTY = 1  # per extra copy of the same skill


# ---------------------------------------------------------------- Module 1
# Student Data Management
def split_cell(text):
    """Turn 'a; b ;c' into a set {'a','b','c'} (lower-case, no blanks)."""
    return {item.strip().lower() for item in text.split(";") if item.strip()}


def load_students(filename):
    """Read students from CSV into a list of dictionaries."""
    students = []
    try:
        with open(filename, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
            if missing:
                raise ValueError("CSV is missing column(s): " + ", ".join(missing))
            for line_no, row in enumerate(reader, start=2):
                name = (row["name"] or "").strip()
                skills = split_cell(row["skills"] or "")
                if not name or not skills:
                    st.warning(f"Row {line_no} skipped: name and at least one skill required.")
                    continue
                students.append({
                    "name": name,
                    "skills": skills,
                    "strengths": split_cell(row["strengths"] or ""),
                    "interests": split_cell(row["interests"] or ""),
                    "preferences": {p.lower() for p in split_cell(row["preferences"] or "")},
                })
    except FileNotFoundError:
        st.info(f"File '{filename}' not found yet. Starting with an empty list.")
    except (ValueError, csv.Error) as err:
        st.error(f"Could not read CSV: {err}")
    return students


def save_students(filename, students):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(REQUIRED_COLUMNS)
        for s in students:
            writer.writerow(
                [s["name"]]
                + [";".join(sorted(s[k])) for k in ("skills", "strengths", "interests", "preferences")]
            )


# ---------------------------------------------------------------- Module 2
# Skill Analysis
def analyse_skills(students):
    """Count how many students have each skill; return a dict."""
    counts = {}
    for s in students:
        for skill in s["skills"]:
            counts[skill] = counts.get(skill, 0) + 1
    return counts


def show_skill_analysis(students):
    counts = analyse_skills(students)
    print("\n--- Skill Analysis ---")
    print(f"Students: {len(students)}   Distinct skills: {len(counts)}")
    rare = sorted(k for k, v in counts.items() if v == 1)
    common = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
    print("Most common :", ", ".join(f"{k} ({v})" for k, v in common))
    print("Rare skills :", ", ".join(rare) if rare else "none")


# ---------------------------------------------------------------- Module 4
# Team Balance Scoring
def score_team(team):
    """Return (total, skill_score, strength_score, compat_score)."""
    all_skills, all_strengths, all_interests = [], set(), []
    for s in team:
        all_skills.extend(s["skills"])
        all_strengths |= s["strengths"]
        all_interests.extend(s["interests"])

    distinct_skills = set(all_skills)
    repeats = len(all_skills) - len(distinct_skills)
    skill_score = SKILL_POINTS * len(distinct_skills) - REPEAT_SKILL_PENALTY * repeats
    strength_score = STRENGTH_POINTS * len(all_strengths)

    # Compatibility: shared interests + satisfied preferences
    shared = sum(1 for i in set(all_interests) if all_interests.count(i) >= 2)
    names = {s["name"].lower() for s in team}
    satisfied = sum(len(s["preferences"] & (names - {s["name"].lower()})) for s in team)
    compat_score = INTEREST_POINTS * shared + PREFERENCE_POINTS * satisfied

    return (
        skill_score + strength_score + compat_score,
        skill_score,
        strength_score,
        compat_score,
    )


def score_arrangement(teams):
    """Overall score = sum of team scores minus a penalty for uneven teams.
    Balancing the *lowest* team matters, so we add the minimum score too."""
    totals = [score_team(t)[0] for t in teams]
    return sum(totals) + min(totals)


# ---------------------------------------------------------------- Module 3
# Team Formation
def validate_team_size(num_students, team_size):
    """Return an error message, or None if the inputs are usable."""
    if team_size <= 0:
        return "Team size must be a positive number."
    if team_size > num_students:
        return "Team size cannot be larger than the number of students."
    if num_students % team_size != 0:
        return (
            f"{num_students} students cannot be split into equal teams of "
            f"{team_size}. Try a team size that divides {num_students}."
        )
    return None


def split_into_teams(students, team_size):
    return [students[i : i + team_size] for i in range(0, len(students), team_size)]


def form_teams(students, team_size, iterations=ITERATIONS):
    """Generate random candidate arrangements, then improve the best one by
    swapping members between teams while the score increases."""
    pool = students[:]
    best_teams, best_score = None, float("-inf")

    for _ in range(iterations):
        random.shuffle(pool)
        teams = split_into_teams(pool, team_size)
        score = score_arrangement(teams)
        if score > best_score:
            best_teams, best_score = [t[:] for t in teams], score

    # Hill-climbing: try every swap of two students from different teams
    improved = True
    while improved:
        improved = False
        for a in range(len(best_teams)):
            for b in range(a + 1, len(best_teams)):
                for i in range(len(best_teams[a])):
                    for j in range(len(best_teams[b])):
                        best_teams[a][i], best_teams[b][j] = best_teams[b][j], best_teams[a][i]
                        new_score = score_arrangement(best_teams)
                        if new_score > best_score:
                            best_score, improved = new_score, True
                        else:  # undo swap
                            best_teams[a][i], best_teams[b][j] = best_teams[b][j], best_teams[a][i]
    return best_teams, best_score


# ---------------------------------------------------------------- Module 5
# Team Report
def show_report(teams):
    print("\n" + "=" * 60)
    print("                 GROUPMATCH - FINAL TEAM REPORT")
    print("=" * 60)
    for number, team in enumerate(teams, start=1):
        total, sk, st, co = score_team(team)
        skills = sorted(set().union(*(m["skills"] for m in team)))
        print(f"\nTeam {number}  |  Balance Score: {total}")
        print(f"  Members : {', '.join(m['name'] for m in team)}")
        print(f"  Skills  : {', '.join(skills)}")
        print(
            f"  Breakdown -> Skill Diversity: {sk}, "
            f"Strength Distribution: {st}, Compatibility: {co}"
        )
    print("\n" + "=" * 60)


def save_report(filename, teams):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["team", "members", "skills", "balance_score"])
        for number, team in enumerate(teams, start=1):
            skills = sorted(set().union(*(m["skills"] for m in team)))
            writer.writerow([
                number,
                "; ".join(m["name"] for m in team),
                "; ".join(skills),
                score_team(team)[0],
            ])


# ---------------------------------------------------------------- Streamlit UI
def init_state():
    if "students" not in st.session_state:
        st.session_state.students = load_students(CSV_FILE)
    if "formed_teams" not in st.session_state:
        st.session_state.formed_teams = None
    if "best_score" not in st.session_state:
        st.session_state.best_score = None


def render_add_student(students):
    st.subheader("1. Add a Student")
    with st.form("add_student_form", clear_on_submit=True):
        name = st.text_input("Name").strip()
        skills_text = st.text_input("Skills (separate with ;)")
        strengths_text = st.text_input("Strengths (separate with ;)")
        interests_text = st.text_input("Interests (separate with ;)")
        prefs_text = st.text_input("Want to work with — names (separate with ;)")
        submitted = st.form_submit_button("Add Student")

    if submitted:
        skills = split_cell(skills_text)
        if not name:
            st.error("Name cannot be empty.")
            return
        if not skills:
            st.error("Enter at least one skill.")
            return

        students.append({
            "name": name,
            "skills": skills,
            "strengths": split_cell(strengths_text),
            "interests": split_cell(interests_text),
            "preferences": {p.lower() for p in split_cell(prefs_text)},
        })
        st.success(f"Added **{name}**.")


def render_view_students(students):
    st.subheader("2. View Students")
    if not students:
        st.info("No students yet.")
        return

    table_rows = [
        {
            "Name": s["name"],
            "Skills": ", ".join(sorted(s["skills"])),
            "Strengths": ", ".join(sorted(s["strengths"])),
            "Interests": ", ".join(sorted(s["interests"])),
            "Preferences": ", ".join(sorted(s["preferences"])),
        }
        for s in students
    ]
    st.dataframe(table_rows, use_container_width=True)


def render_skill_analysis(students):
    st.subheader("3. Skill Analysis")
    if not students:
        st.info("No students yet.")
        return

    counts = analyse_skills(students)
    col1, col2 = st.columns(2)
    col1.metric("Students", len(students))
    col2.metric("Distinct Skills", len(counts))

    rare = sorted(k for k, v in counts.items() if v == 1)
    common = sorted(counts.items(), key=lambda kv: -kv[1])[:5]

    st.write("**Most common:**", ", ".join(f"{k} ({v})" for k, v in common) or "none")
    st.write("**Rare skills:**", ", ".join(rare) if rare else "none")

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        show_skill_analysis(students)
    with st.expander("Text Summary"):
        st.code(buf.getvalue().strip())


def render_form_teams(students):
    st.subheader("4. Form Teams")
    if not students:
        st.info("No students yet.")
        return

    team_size = st.number_input("Required team size", min_value=1, step=1, value=2)
    iterations = st.number_input(
        "Candidate arrangements to test",
        min_value=100,
        max_value=20000,
        step=500,
        value=ITERATIONS,
    )

    if st.button("Form Optimal Teams", type="primary"):
        error = validate_team_size(len(students), int(team_size))
        if error:
            st.error(error)
            return
        teams, score = form_teams(students, int(team_size), iterations=int(iterations))
        st.session_state.formed_teams = teams
        st.session_state.best_score = score

    teams = st.session_state.formed_teams
    if teams is not None:
        st.success(f"Arrangement Score: **{st.session_state.best_score}**")

        for number, team in enumerate(teams, start=1):
            total, sk, st_score, co = score_team(team)
            skills = sorted(set().union(*(m["skills"] for m in team)))
            with st.container(border=True):
                st.markdown(f"**Team {number}** — Balance Score: `{total}`")
                st.write("**Members:**", ", ".join(m["name"] for m in team))
                st.write("**Skills:**", ", ".join(skills) if skills else "none")
                st.caption(
                    f"Breakdown -> Skill Diversity: {sk} | "
                    f"Strength Distribution: {st_score} | Compatibility: {co}"
                )

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            show_report(teams)
        with st.expander("Console-Style Final Report"):
            st.code(buf.getvalue().strip())

        if st.button("Save Report to CSV"):
            save_report(REPORT_FILE, teams)
            st.success(f"Report saved to `{REPORT_FILE}`.")


def render_save_students(students):
    st.subheader("5. Save Students to CSV")
    st.write(f"Target file: `{CSV_FILE}` ({len(students)} student(s) in memory)")
    if st.button("Save Students to CSV"):
        save_students(CSV_FILE, students)
        st.success(f"Saved {len(students)} students to `{CSV_FILE}`.")


def main():
    st.set_page_config(page_title="GroupMatch", page_icon="🤝", layout="wide")
    st.title("GroupMatch - Smart Student Team Formation System")
    init_state()

    students = st.session_state.students
    st.caption(f"Current CSV source: `{CSV_FILE}` | Loaded students: {len(students)}")

    menu = st.sidebar.radio(
        "Menu",
        [
            "1. Add a student",
            "2. View students",
            "3. Skill analysis",
            "4. Form teams",
            "5. Save students to CSV",
        ],
    )

    if menu == "1. Add a student":
        render_add_student(students)
    elif menu == "2. View students":
        render_view_students(students)
    elif menu == "3. Skill analysis":
        render_skill_analysis(students)
    elif menu == "4. Form teams":
        render_form_teams(students)
    elif menu == "5. Save students to CSV":
        render_save_students(students)


if __name__ == "__main__":
    main()