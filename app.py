
import streamlit as st
import pandas as pd
import json
import re
import time
from datetime import date
from pypdf import PdfReader
from openai import OpenAI

# =========================================================
# STUDYSMART AI - EXPANDED STUDENT LEARNING PLATFORM
# =========================================================

st.set_page_config(
    page_title="StudySmart AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ------------------------- THEME --------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp {
    background: linear-gradient(135deg, #f5f3ff 0%, #eef6ff 52%, #fff7ed 100%);
    color: #1e293b;
}
.block-container { padding-top: 1.7rem; padding-bottom: 3rem; }
h1, h2, h3 { color: #312e81 !important; font-weight: 800 !important; }
p, label, li, .stMarkdown { color: #334155; }
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #21145f 0%, #43308d 55%, #5b21b6 100%);
}
section[data-testid="stSidebar"] * { color: #fff !important; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: rgba(255,255,255,.08); border-radius: 10px;
    padding: 8px 12px; margin-bottom: 5px;
}
.hero {
    background: linear-gradient(110deg, #312e81, #6d28d9 65%, #8b5cf6);
    border-radius: 24px; padding: 30px 32px; color: white;
    box-shadow: 0 12px 30px rgba(76,29,149,.18); margin-bottom: 20px;
}
.hero h1, .hero h2, .hero p { color: white !important; }
.hero p { opacity: .92; }
.info-card {
    background: rgba(255,255,255,.94); border: 1px solid #e2e8f0;
    border-radius: 18px; padding: 20px; box-shadow: 0 5px 18px rgba(49,46,129,.07);
    min-height: 120px; margin-bottom: 12px;
}
.info-card h3 { margin-top: 0; }
div[data-testid="stMetric"] {
    background: white; border: 1px solid #e0e7ff; border-radius: 16px;
    padding: 16px; box-shadow: 0 4px 14px rgba(49,46,129,.06);
}
.stButton > button, .stDownloadButton > button {
    background: linear-gradient(90deg, #4f46e5, #7c3aed);
    color: white !important; border: 0; border-radius: 11px;
    font-weight: 700; padding: .55rem 1rem;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background: linear-gradient(90deg, #3730a3, #6d28d9);
    border: 0; color: white !important;
}
.stTextInput input, .stTextArea textarea, .stNumberInput input,
.stDateInput input, [data-baseweb="select"] {
    background: white !important; color: #172554 !important;
    border-radius: 10px !important;
}
div[data-testid="stAlert"] { border-radius: 12px; }
.pill {
    display:inline-block; padding:5px 11px; border-radius:99px;
    background:#ede9fe; color:#5b21b6; font-size:12px; font-weight:700;
}
.small-muted { color:#64748b; font-size:13px; }
hr { border-color: #ddd6fe; }
</style>
""", unsafe_allow_html=True)

# ---------------------- SESSION STATE --------------------

DEFAULTS = {
    "student_name": "",
    "course": "",
    "semester": "Semester 1",
    "subjects": [],
    "exams": [],
    "study_log": [],
    "quiz_history": [],
    "points": 0,
    "chat": [],
    "pdf_text": "",
    "pdf_name": "",
    "pdf_notes": "",
    "quiz_questions": [],
    "quiz_answers": {},
    "quiz_submitted": False,
    "api_key": "",
    "model_name": "gpt-5.5",
    "web_search": False,
    "focus_started": None,
    "focus_subject": "",
    "focus_minutes": 25,
    "focus_done": False,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------------------- HELPER FUNCTIONS -----------------

def get_client():
    key = st.session_state.api_key.strip()

    if not key:
        return None

    return OpenAI(api_key=key)


def ask_ai(prompt, context="", history=None, use_web=False):

    client = get_client()

    if client is None:
        raise ValueError(
            "Add your API key in Settings to enable the AI features."
        )

    instructions = (
        "You are StudySmart AI, a helpful, friendly and accurate study companion. "
        "Explain concepts clearly for a college student. Use headings, examples, "
        "step-by-step explanations and simple language when useful. "
        "Answer general educational questions too. If you are uncertain, say so. "
        "Do not invent citations, exam papers, or facts."
    )

    conversation = []

    if history:
        for item in history[-12:]:
            if item.get("role") in ("user", "assistant"):
                conversation.append({
                    "role": item["role"],
                    "content": item["content"]
                })

    user_text = prompt

    if context:
        user_text += (
            "\n\nUse this uploaded study material as context where relevant:\n"
            + context[:45000]
        )

    conversation.append({
        "role": "user",
        "content": user_text
    })

    kwargs = {
        "model": st.session_state.model_name.strip() or "gpt-5.5",
        "instructions": instructions,
        "input": conversation,
        "max_output_tokens": 1800,
    }

    if use_web:
        kwargs["tools"] = [{"type": "web_search"}]

    response = client.responses.create(**kwargs)

    return response.output_text


def extract_pdf_text(uploaded_file):

    reader = PdfReader(uploaded_file)

    pages = []

    for page in reader.pages:
        pages.append(page.extract_text() or "")

    return "\n\n".join(pages).strip()


def clean_json(text):

    text = text.strip()

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return text


def generate_questions(topic, source_text="", count=8):

    prompt = f"""
Create {count} multiple-choice study questions about: {topic}.
Use the supplied notes if present. Return ONLY valid JSON in this exact format:
{{
 "questions": [
  {{
   "question": "Question text",
   "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
   "answer": 0,
   "explanation": "Short explanation"
  }}
 ]
}}
The answer must be an integer from 0 to 3. Make questions educational and unambiguous.
"""

    raw = ask_ai(prompt, context=source_text)

    data = json.loads(clean_json(raw))

    questions = data.get("questions", [])

    valid = []

    for q in questions:

        options = q.get("options", [])
        answer = q.get("answer")

        if (
            q.get("question")
            and len(options) == 4
            and isinstance(answer, int)
            and 0 <= answer <= 3
        ):

            valid.append({
                "question": q["question"],
                "options": options,
                "answer": answer,
                "explanation": q.get("explanation", "")
            })

    if not valid:
        raise ValueError(
            "The AI did not return questions in the expected format. Please try again."
        )

    return valid


def award_points(amount, reason):

    st.session_state.points += amount

    st.toast(
        f"+{amount} points: {reason}",
        icon="🏆"
    )


# --------------------------- SIDEBAR ----------------------

with st.sidebar:

    st.markdown(
        "<h1 style='color:white;margin-bottom:0'>🎓 StudySmart AI</h1>",
        unsafe_allow_html=True
    )

    st.caption("YOUR PERSONAL LEARNING SPACE")

    st.divider()

    page = st.radio(
        "EXPLORE",
        [
            "🏠 Home",
            "💬 AI Study Companion",
            "📄 PDF Study Lab",
            "🧠 Quiz Arena",
            "📅 Smart Planner",
            "⏱️ Focus Zone",
            "📊 Progress & Rewards",
            "👤 My Profile",
            "⚙️ Settings",
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown(
        f"<div style='background:rgba(255,255,255,.12);padding:14px;border-radius:14px'>"
        f"<div style='font-size:13px;opacity:.85'>YOUR REWARD POINTS</div>"
        f"<div style='font-size:30px;font-weight:800'>🏆 {st.session_state.points}</div>"
        f"<div style='font-size:12px;opacity:.8'>Keep learning every day!</div></div>",
        unsafe_allow_html=True
    )

    st.caption("StudySmart AI • Student Edition")


# ----------------------------- HOME ----------------------

if page == "🏠 Home":

    name = st.session_state.student_name or "Learner"

    st.markdown(
        f"<div class='hero'><div class='pill'>YOUR LEARNING DASHBOARD</div>"
        f"<h1 style='font-size:38px;margin:12px 0 4px'>Welcome to StudySmart AI, {name}! 👋</h1>"
        f"<p style='font-size:17px'>Learn smarter. Ask anything. Prepare confidently.</p>"
        f"<p>One space for your AI study companion, notes, quizzes, planning and progress.</p></div>",
        unsafe_allow_html=True
    )

    total_minutes = sum(
        x["minutes"] for x in st.session_state.study_log
    )

    quiz_count = len(st.session_state.quiz_history)

    avg_score = (
        round(
            sum(x["percent"] for x in st.session_state.quiz_history)
            / quiz_count
        )
        if quiz_count else 0
    )

    a, b, c, d = st.columns(4)

    a.metric("📚 Subjects", len(st.session_state.subjects))
    b.metric("⏰ Study hours", round(total_minutes / 60, 1))
    c.metric("🧠 Quizzes taken", quiz_count)
    d.metric("🏆 Reward points", st.session_state.points)

    st.subheader("✨ Your study tools")

    cards = [
        ("💬 AI Study Companion", "Ask open-ended questions and explore topics.", "Chat with your AI"),
        ("📄 PDF Study Lab", "Turn your class notes into summaries and revision material.", "Study your PDF"),
        ("🧠 Quiz Arena", "Practise MCQs, check explanations and earn points.", "Start a quiz"),
        ("📅 Smart Planner", "Organise subjects, exams and daily study time.", "Plan my study"),
        ("⏱️ Focus Zone", "Use focused study sessions and record your work.", "Start focusing"),
        ("📊 Progress & Rewards", "See your learning progress and achievements.", "View progress"),
    ]

    cols = st.columns(3)

    for i, (title, desc, action) in enumerate(cards):

        with cols[i % 3]:

            st.markdown(
                f"<div class='info-card'><h3>{title}</h3><p>{desc}</p>"
                f"<span class='small-muted'>{action} →</span></div>",
                unsafe_allow_html=True
            )

    st.subheader("🚀 Quick start")

    x, y = st.columns(2)

    with x:
        st.info("1. Add your subjects and upcoming exam dates in Smart Planner.")
        st.info("2. Upload your notes in PDF Study Lab to create revision material.")

    with y:
        st.info("3. Use the AI Study Companion for explanations and doubts.")
        st.info("4. Take quizzes and earn points as you practise.")

    if not st.session_state.api_key:

        st.warning(
            "AI chat, AI-generated notes and AI quiz creation need an API key. "
            "Add it in ⚙️ Settings. The planner, focus tracker and progress tools work without it."
        )


# ----------------------- AI COMPANION ---------------------

elif page == "💬 AI Study Companion":

    st.title("💬 AI Study Companion")

    st.write(
        "Ask questions, learn concepts, brainstorm ideas or get help understanding your study material."
    )

    if st.session_state.pdf_text:

        st.success(
            f"PDF context available: {st.session_state.pdf_name}. You can ask questions about it."
        )

    if not st.session_state.api_key:
        st.warning(
            "Connect an AI API key in Settings to activate open-ended AI chat."
        )

    for msg in st.session_state.chat:

        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Ask me anything about your studies...")

    use_web = st.checkbox(
        "Use web search for questions that need current online information",
        value=st.session_state.web_search
    )

    if prompt:

        st.session_state.chat.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):

            try:

                with st.spinner("Thinking..."):

                    answer = ask_ai(
                        prompt,
                        context=st.session_state.pdf_text,
                        history=st.session_state.chat[:-1],
                        use_web=use_web
                    )

                st.markdown(answer)

                st.session_state.chat.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception as e:

                st.error(f"AI request could not be completed: {e}")

                st.session_state.chat.pop()

    col1, col2 = st.columns(2)

    with col1:

        if st.button("🧹 Clear conversation"):

            st.session_state.chat = []

            st.rerun()

    with col2:

        if st.button("📚 Ask about uploaded PDF"):

            if st.session_state.pdf_text:

                st.session_state.chat.append({
                    "role": "user",
                    "content": "Please explain the main ideas in my uploaded PDF in simple language."
                })

                st.rerun()

            else:

                st.info("Upload a PDF first in PDF Study Lab.")


# --------------------------- PDF LAB ----------------------

elif page == "📄 PDF Study Lab":

    st.title("📄 PDF Study Lab")

    st.write(
        "Upload lecture notes or a textbook extract. Extract the text, create revision notes and generate a quiz."
    )

    uploaded = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"]
    )

    if uploaded:

        try:

            extracted = extract_pdf_text(uploaded)

            if extracted:

                st.session_state.pdf_text = extracted
                st.session_state.pdf_name = uploaded.name

                st.success(
                    f"Read {len(extracted):,} characters from {uploaded.name}."
                )

            else:

                st.warning(
                    "No selectable text was found. This may be a scanned PDF; OCR would be needed."
                )

        except Exception as e:

            st.error(f"Could not read this PDF: {e}")

    if st.session_state.pdf_text:

        st.markdown(
            f"<span class='pill'>ACTIVE DOCUMENT: {st.session_state.pdf_name}</span>",
            unsafe_allow_html=True
        )

        st.text_area(
            "Extracted text preview",
            st.session_state.pdf_text[:5000],
            height=180
        )

        st.download_button(
            "⬇️ Download extracted text (.txt)",
            data=st.session_state.pdf_text,
            file_name="extracted_study_notes.txt",
            mime="text/plain"
        )

        st.divider()

        c1, c2 = st.columns(2)

        with c1:

            if st.button(
                "✨ Create AI revision notes",
                use_container_width=True
            ):

                try:

                    with st.spinner("Creating revision notes..."):

                        st.session_state.pdf_notes = ask_ai(
                            "Create clear, well-organised revision notes from this document. Include a short overview, key concepts, definitions, important points and a final quick-revision checklist. Do not add unsupported facts.",
                            context=st.session_state.pdf_text
                        )

                    award_points(5, "Created revision notes")

                except Exception as e:

                    st.error(str(e))

        with c2:

            if st.button(
                "🧠 Create quiz from this PDF",
                use_container_width=True
            ):

                try:

                    with st.spinner("Building your quiz..."):

                        st.session_state.quiz_questions = generate_questions(
                            st.session_state.pdf_name,
                            st.session_state.pdf_text,
                            8
                        )

                    st.session_state.quiz_answers = {}
                    st.session_state.quiz_submitted = False

                    st.success("Quiz is ready! Open Quiz Arena.")

                    award_points(5, "Prepared a PDF quiz")

                except Exception as e:

                    st.error(str(e))

        if st.session_state.pdf_notes:

            st.subheader("📝 Your revision notes")

            st.markdown(st.session_state.pdf_notes)

            st.download_button(
                "⬇️ Download revision notes",
                data=st.session_state.pdf_notes,
                file_name="StudySmart_revision_notes.txt",
                mime="text/plain"
            )

        with st.expander("How PDF reading works"):

            st.write(
                "This version extracts selectable text from PDFs. "
                "Scanned pages that contain only images need OCR, which is not included in this first version."
            )

    else:

        st.info(
            "Upload a text-based PDF to begin. Your document stays in this app session and is not saved permanently."
        )


# -------------------------- QUIZ ARENA ---------------------

elif page == "🧠 Quiz Arena":

    st.title("🧠 Quiz Arena")

    st.write(
        "Practise, learn from explanations and collect reward points."
    )

    with st.form("quiz_setup"):

        topic = st.text_input(
            "Quiz topic",
            placeholder="Example: Operating System - CPU Scheduling"
        )

        number = st.select_slider(
            "Number of questions",
            options=[5, 8, 10, 15],
            value=8
        )

        difficulty = st.selectbox(
            "Difficulty",
            ["Beginner", "Intermediate", "Advanced"]
        )

        make_quiz = st.form_submit_button("✨ Generate AI Quiz")

    if make_quiz:

        try:

            with st.spinner("Preparing questions..."):

                source = st.session_state.pdf_text

                st.session_state.quiz_questions = generate_questions(
                    f"{topic or st.session_state.pdf_name} ({difficulty})",
                    source,
                    number
                )

            st.session_state.quiz_answers = {}
            st.session_state.quiz_submitted = False

            st.success("Your quiz is ready below!")

        except Exception as e:

            st.error(f"Could not generate quiz: {e}")

    questions = st.session_state.quiz_questions

    if questions:

        st.divider()

        st.subheader(f"📝 Your quiz • {len(questions)} questions")

        if not st.session_state.quiz_submitted:

            with st.form("answer_quiz"):

                selected = {}

                for i, q in enumerate(questions):

                    st.markdown(
                        f"**Q{i+1}. {q['question']}**"
                    )

                    selected[i] = st.radio(
                        "Choose one answer",
                        options=list(range(4)),
                        format_func=lambda n, opts=q["options"]: opts[n],
                        key=f"quiz_choice_{i}",
                        index=None
                    )

                    st.markdown("---")

                submitted = st.form_submit_button(
                    "✅ Submit my answers"
                )

            if submitted:

                st.session_state.quiz_answers = selected
                st.session_state.quiz_submitted = True

                score = sum(
                    1 for i, q in enumerate(questions)
                    if selected.get(i) == q["answer"]
                )

                percent = round(
                    score / len(questions) * 100
                )

                points = score * 10 + (
                    20 if percent == 100 else 0
                )

                st.session_state.quiz_history.append({
                    "date": str(date.today()),
                    "topic": topic or st.session_state.pdf_name or "Practice quiz",
                    "score": score,
                    "total": len(questions),
                    "percent": percent
                })

                award_points(points, "Quiz completed")

                st.rerun()

        else:

            score = sum(
                1 for i, q in enumerate(questions)
                if st.session_state.quiz_answers.get(i) == q["answer"]
            )

            percent = round(
                score / len(questions) * 100
            )

            st.metric(
                "Your score",
                f"{score} / {len(questions)}",
                f"{percent}%"
            )

            st.progress(percent / 100)

            if percent >= 80:

                st.success(
                    "Excellent work! You have earned a strong score. 🌟"
                )

            elif percent >= 50:

                st.info(
                    "Good effort. Review the explanations and try again."
                )

            else:

                st.warning(
                    "Keep practising. Review the explanations and repeat the quiz."
                )

            for i, q in enumerate(questions):

                chosen = st.session_state.quiz_answers.get(i)

                correct = chosen == q["answer"]

                st.markdown(
                    f"**Q{i+1}. {q['question']}**"
                )

                st.write(
                    "Your answer:",
                    q["options"][chosen] if chosen is not None else "Not answered"
                )

                st.write(
                    "Correct answer:",
                    q["options"][q["answer"]]
                )

                if correct:
                    st.success("Correct")
                else:
                    st.error("Needs review")

                st.caption(q.get("explanation", ""))

                st.divider()

            if st.button("🔁 Try another quiz"):

                st.session_state.quiz_questions = []
                st.session_state.quiz_answers = {}
                st.session_state.quiz_submitted = False

                st.rerun()

    else:

        st.info(
            "Generate a quiz above. AI-generated quizzes require an API key in Settings."
        )


# ------------------------- SMART PLANNER -------------------

elif page == "📅 Smart Planner":

    st.title("📅 Smart Study Planner")

    st.write(
        "Add your subjects and exam dates. Create a suggested daily time split based on subject difficulty."
    )

    with st.expander("➕ Add a subject", expanded=True):

        with st.form("add_subject"):

            subject_name = st.text_input(
                "Subject name",
                placeholder="Operating Systems"
            )

            level = st.selectbox(
                "Difficulty",
                ["Easy", "Medium", "Hard"]
            )

            hours_week = st.number_input(
                "Target hours per week",
                min_value=1,
                max_value=30,
                value=4
            )

            add_subject = st.form_submit_button("Add subject")

        if add_subject:

            if subject_name.strip():

                if any(
                    s["name"].lower() == subject_name.strip().lower()
                    for s in st.session_state.subjects
                ):

                    st.warning("That subject is already on your list.")

                else:

                    st.session_state.subjects.append({
                        "name": subject_name.strip(),
                        "level": level,
                        "hours": int(hours_week)
                    })

                    st.success("Subject added.")

                    st.rerun()

            else:

                st.warning("Enter a subject name.")

    if st.session_state.subjects:

        st.subheader("Your subjects")

        for i, subject in enumerate(st.session_state.subjects):

            a, b, c = st.columns([3, 2, 1])

            a.write(f"📘 **{subject['name']}**")

            b.write(
                f"{subject['level']} • {subject['hours']} h/week"
            )

            if c.button("Remove", key=f"del_sub_{i}"):

                st.session_state.subjects.pop(i)

                st.rerun()

        st.divider()

        st.subheader("🗓️ Add an exam")

        with st.form("exam_form"):

            exam_title = st.text_input("Exam / test name")

            exam_subject = st.selectbox(
                "Subject",
                [s["name"] for s in st.session_state.subjects]
            )

            exam_day = st.date_input(
                "Exam date",
                min_value=date.today()
            )

            add_exam = st.form_submit_button("Save exam date")

        if add_exam:

            if exam_title.strip():

                st.session_state.exams.append({
                    "title": exam_title.strip(),
                    "subject": exam_subject,
                    "date": str(exam_day)
                })

                st.success("Exam date saved.")

                st.rerun()

            else:

                st.warning("Enter an exam name.")

        if st.session_state.exams:

            st.subheader("⏳ Exam countdown")

            for exam in sorted(
                st.session_state.exams,
                key=lambda x: x["date"]
            ):

                days = (
                    date.fromisoformat(exam["date"]) - date.today()
                ).days

                st.markdown(
                    f"<div class='info-card'><h3>{exam['title']}</h3>"
                    f"<p>{exam['subject']} • {exam['date']}</p>"
                    f"<h2>{days} days remaining</h2></div>",
                    unsafe_allow_html=True
                )

        st.divider()

        st.subheader("✨ Generate a daily study split")

        available = st.slider(
            "Study time available each day (hours)",
            1, 12, 3
        )

        if st.button("Build my timetable"):

            weights = {
                "Easy": 1.0,
                "Medium": 1.5,
                "Hard": 2.0
            }

            total = sum(
                weights[s["level"]]
                for s in st.session_state.subjects
            )

            plan = []

            for s in st.session_state.subjects:

                minutes = round(
                    available * 60 * weights[s["level"]] / total
                )

                plan.append({
                    "Subject": s["name"],
                    "Difficulty": s["level"],
                    "Suggested minutes": minutes
                })

            df = pd.DataFrame(plan)

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            st.bar_chart(
                df.set_index("Subject")["Suggested minutes"]
            )

            st.caption(
                "This is a suggested split. Adjust it to match your syllabus, deadlines and energy."
            )

    else:

        st.info("Add your first subject to start planning.")


# -------------------------- FOCUS ZONE ---------------------

elif page == "⏱️ Focus Zone":

    st.title("⏱️ Focus Zone")

    st.write(
        "Choose a subject and complete a focused study session. You can use a 25-minute or custom session."
    )

    subjects = (
        [s["name"] for s in st.session_state.subjects]
        or ["General study"]
    )

    c1, c2 = st.columns(2)

    with c1:

        focus_subject = st.selectbox(
            "What are you studying?",
            subjects
        )

    with c2:

        focus_minutes = st.select_slider(
            "Session length",
            options=[15, 20, 25, 30, 45, 60],
            value=25
        )

    if st.session_state.focus_started is None:

        if st.button("▶️ Start focus session"):

            st.session_state.focus_started = time.time()
            st.session_state.focus_subject = focus_subject
            st.session_state.focus_minutes = focus_minutes
            st.session_state.focus_done = False

            st.rerun()

    else:

        elapsed = int(
            (time.time() - st.session_state.focus_started) / 60
        )

        remaining = max(
            0,
            st.session_state.focus_minutes - elapsed
        )

        st.markdown(
            f"<div class='hero'><h2>Stay focused ✨</h2>"
            f"<p>{st.session_state.focus_subject}</p>"
            f"<h1 style='font-size:52px'>{remaining:02d} min left</h1>"
            f"<p>Elapsed: {elapsed} minutes</p></div>",
            unsafe_allow_html=True
        )

        st.progress(
            min(1.0, elapsed / max(1, st.session_state.focus_minutes))
        )

        st.caption(
            "The timer updates when the page reruns. Use the Refresh timer button to update the display."
        )

        a, b = st.columns(2)

        with a:

            if st.button("🔄 Refresh timer"):
                st.rerun()

        with b:

            if st.button("✅ Finish and save session"):

                actual = max(
                    1,
                    min(elapsed, st.session_state.focus_minutes)
                )

                st.session_state.study_log.append({
                    "date": str(date.today()),
                    "subject": st.session_state.focus_subject,
                    "minutes": actual
                })

                award_points(10, "Completed a focus session")

                st.session_state.focus_started = None
                st.session_state.focus_done = True

                st.success(f"Saved {actual} minutes of study.")

                st.rerun()

        if remaining == 0:

            st.success(
                "Your planned focus time has passed. Finish and save your session when ready."
            )

    if st.session_state.focus_started is None:

        st.info(
            "Tip: Put away distractions, choose one small goal and focus on one subject."
        )


# ---------------------- PROGRESS & REWARDS -----------------

elif page == "📊 Progress & Rewards":

    st.title("📊 Progress & Rewards")

    total_minutes = sum(
        x["minutes"] for x in st.session_state.study_log
    )

    quizzes = st.session_state.quiz_history

    average = (
        round(
            sum(x["percent"] for x in quizzes) / len(quizzes)
        )
        if quizzes else 0
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Total study time",
        f"{total_minutes // 60}h {total_minutes % 60}m"
    )

    b.metric(
        "Study sessions",
        len(st.session_state.study_log)
    )

    c.metric(
        "Quiz average",
        f"{average}%"
    )

    d.metric(
        "Reward points",
        st.session_state.points
    )

    st.subheader("🏅 Achievement shelf")

    achievements = [
        ("🌱 First Steps", len(st.session_state.study_log) >= 1, "Save your first study session"),
        ("🔥 Focus Builder", len(st.session_state.study_log) >= 5, "Complete 5 study sessions"),
        ("🧠 Quiz Explorer", len(quizzes) >= 1, "Complete your first quiz"),
        ("⭐ Quiz Champion", any(q["percent"] == 100 for q in quizzes), "Get 100% in a quiz"),
        ("📚 Subject Organiser", len(st.session_state.subjects) >= 3, "Add 3 subjects"),
        ("🏆 100 Points Club", st.session_state.points >= 100, "Earn 100 reward points"),
    ]

    cols = st.columns(3)

    for i, (title, unlocked, desc) in enumerate(achievements):

        with cols[i % 3]:

            status = "UNLOCKED" if unlocked else "LOCKED"

            bg = "#dcfce7" if unlocked else "#f1f5f9"

            st.markdown(
                f"<div class='info-card' style='background:{bg}'>"
                f"<h3>{title}</h3><p>{desc}</p><span class='pill'>{status}</span></div>",
                unsafe_allow_html=True
            )

    if st.session_state.study_log:

        st.subheader("📈 Study time by subject")

        df = pd.DataFrame(st.session_state.study_log)

        st.bar_chart(
            df.groupby("subject")["minutes"].sum()
        )

        st.subheader("Recent study sessions")

        st.dataframe(
            df.sort_values("date", ascending=False),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Your study chart will appear after you save a study session."
        )

    if quizzes:

        st.subheader("🧠 Quiz performance")

        qdf = pd.DataFrame(quizzes)

        st.line_chart(qdf["percent"])

        st.dataframe(
            qdf,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Complete a quiz to see your quiz performance chart."
        )


# --------------------------- PROFILE -----------------------

elif page == "👤 My Profile":

    st.title("👤 My Student Profile")

    with st.form("profile"):

        name = st.text_input(
            "Your name",
            value=st.session_state.student_name
        )

        course = st.text_input(
            "Course / programme",
            value=st.session_state.course,
            placeholder="Computer Science Engineering"
        )

        semester = st.selectbox(
            "Semester",
            [f"Semester {i}" for i in range(1, 9)],
            index=[
                f"Semester {i}" for i in range(1, 9)
            ].index(st.session_state.semester)
        )

        save_profile = st.form_submit_button("💾 Save profile")

    if save_profile:

        st.session_state.student_name = name.strip()
        st.session_state.course = course.strip()
        st.session_state.semester = semester

        award_points(5, "Completed your profile")

        st.success("Profile saved for this app session.")

    st.write(
        "**Name:**",
        st.session_state.student_name or "Not set"
    )

    st.write(
        "**Course:**",
        st.session_state.course or "Not set"
    )

    st.write(
        "**Semester:**",
        st.session_state.semester
    )


# --------------------------- SETTINGS -----------------------

elif page == "⚙️ Settings":

    st.title("⚙️ Settings & AI Connection")

    st.write(
        "Connect an AI model to activate open-ended chat, PDF summaries and AI-generated quizzes."
    )

    st.warning(
        "Keep your API key private. Do not paste it into app.py, GitHub, screenshots or messages."
    )

    api_key = st.text_input(
        "OpenAI API key",
        type="password",
        value=st.session_state.api_key,
        help="The key is kept in this Streamlit session only; this code does not write it into app.py."
    )

    model = st.text_input(
        "Model name",
        value=st.session_state.model_name,
        help="Use a model name enabled for your API account."
    )

    web = st.checkbox(
        "Enable web search in AI Study Companion",
        value=st.session_state.web_search
    )

    if st.button("Save AI settings"):

        st.session_state.api_key = api_key.strip()
        st.session_state.model_name = model.strip() or "gpt-5.5"
        st.session_state.web_search = web

        st.success("Settings saved for this session.")

    st.divider()

    st.subheader("What works with and without an API key?")

    st.markdown("""
    **Works without an API key**
    - Student profile and subject list
    - Exam countdown and timetable suggestions
    - Focus-session tracking
    - Progress charts, quiz history and reward points

    **Needs an API key**
    - Open-ended AI Study Companion
    - AI-generated PDF revision notes
    - AI-generated MCQ quizzes
    - Optional web search from the AI assistant
    """)

    st.caption(
        "API usage may have separate costs and limits. A ChatGPT subscription does not automatically include API credits. Ask a parent or guardian before enabling any paid API billing."
    )

    st.divider()

    st.subheader("About this version")

    st.write(
        "This is a student project prototype. Session data and your API key are not stored in a permanent database. Refreshing or restarting the app may clear them. PDF extraction works with selectable text; scanned PDFs need OCR."
    )


# ----------------------------- FOOTER ----------------------

st.divider()

st.markdown(
    "<div style='text-align:center;padding:10px;color:#64748b'>"
    "<b style='color:#4f46e5'>🎓 StudySmart AI</b><br>"
    "Learn better • Plan smarter • Practise consistently<br>"
    "<span style='font-size:12px'>Student learning platform prototype</span></div>",
    unsafe_allow_html=True
)
