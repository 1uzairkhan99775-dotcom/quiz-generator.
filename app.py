import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq API free-tier models")

# Sidebar configuration
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        help="Get a free API key from console.groq.com",
    )
    model_name = st.selectbox(
        "Model",
        options=[
            "openai/gpt-oss-20b",
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
        ],
        index=0,
    )
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

topic = st.text_input("Enter a Quiz Topic", placeholder="e.g., Operating Systems, SQL Joins, World History")


def generate_quiz(client: Groq, model: str, quiz_topic: str, count: int, level: str) -> list[dict]:
    prompt = f"""
Create {count} multiple-choice quiz questions on the topic "{quiz_topic}" at "{level}" difficulty.
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text here",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Brief explanation of why this answer is correct."
    }}
  ]
}}
Make sure "answer" matches one of the 4 strings in "options" verbatim.
"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a precise quiz generator that outputs strictly valid JSON.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.5,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    data = json.loads(content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or invalid question list.")
    return questions


if st.button("Generate Quiz", type="primary"):
    if not api_key.strip():
        st.error("Please enter your Groq API key in the sidebar or set `GROQ_API_KEY` in a `.env` file.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                groq_client = Groq(api_key=api_key.strip())
                st.session_state["quiz_questions"] = generate_quiz(
                    groq_client, model_name, topic.strip(), num_questions, difficulty
                )
                st.session_state["submitted"] = False
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")

# Render quiz if available
if "quiz_questions" in st.session_state and st.session_state["quiz_questions"]:
    questions = st.session_state["quiz_questions"]
    user_answers = {}

    st.divider()
    for idx, item in enumerate(questions):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        user_answers[idx] = st.radio(
            f"**Q{idx + 1}. {q_text}**",
            options=options,
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Quiz"):
        st.session_state["submitted"] = True

    if st.session_state.get("submitted"):
        score = 0
        st.divider()
        st.subheader("Results & Explanations")
        for idx, item in enumerate(questions):
            correct = item.get("answer", "")
            explanation = item.get("explanation", "")
            picked = user_answers.get(idx)
            is_correct = picked == correct
            if is_correct:
                score += 1
                st.success(f"**Q{idx + 1}:** Correct! ({correct})")
            else:
                st.error(f"**Q{idx + 1}:** Your answer: `{picked or 'None'}` | Correct answer: `{correct}`")
            if explanation:
                st.caption(explanation)

        st.info(f"**Final Score:** {score} / {len(questions)}")