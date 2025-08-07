import streamlit as st
import os
from groq import Groq
import pandas as pd
from datetime import datetime

# === ⚙ Config =============
# Use st.secrets for deployment, or os.environ. Hard-coding is for local testing ONLY.
# Ensure you have a key named "GROQ_API_KEY" in your Streamlit secrets.
# NEW CODE (SECURE FOR DEPLOYMENT)
# This will try to get the key from Streamlit's secrets manager.
# It will only work once the app is deployed and the secret is set.
groq_api_key = st.secrets["GROQ_API_KEY"]

client = Groq(api_key=groq_api_key)

# === 🎯 UI: User Input ===
st.title("🧠 Smart Survey MVP (Groq LLM + Streamlit)")

# Initialize session state for questions if it doesn't exist
if 'questions' not in st.session_state:
    st.session_state.questions = []

topic = st.text_input("📌 Enter your survey topic")
question_count = st.selectbox("📋 How many LLM questions to generate?", [3, 5, 7, 10], index=1)

# === ▶ Step 1: Generate Questions Button ===
if st.button("Generate Questions", key="generate_btn"):
    if topic and groq_api_key:
        with st.spinner("Generating questions using Groq LLM..."):
            try:
                prompt = (
                    f"Generate {question_count} concise, unbiased survey questions "
                    f"on the topic '{topic}'. Output as a numbered list. "
                    "Each question should be on a new line."
                )
                completion = client.chat.completions.create(
                    model="llama3-70b-8192",
                    messages=[
                        {"role": "system", "content": "You are an expert survey designer."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=512, # Correct parameter name is max_tokens
                )
                # NEW, CORRECTED CODE in the `if st.button(...)` block:
                llm_text = completion.choices[0].message.content
                raw_lines = llm_text.split("\n")

                # Filter for lines that start with a digit, which are the actual questions.
                # This will ignore any introductory sentences from the LLM.
                st.session_state.questions = [
                    q.strip("–-•1234567890. ").strip()  # Clean up the line
                    for q in raw_lines                   # For each line in the response
                    if q.strip() and q.strip()[0].isdigit() # Keep it ONLY if it starts with a number
        ]

                if not st.session_state.questions:
                     st.error("⚠️ LLM did not return any questions. Try a different topic.")
                else:
                    # Rerun to display the form cleanly after generation
                    st.rerun()

            except Exception as e:
                st.error(f"An error occurred with the API call: {e}")
    elif not topic:
        st.warning("Please enter a topic first.")
    else:
        st.error("⚠️ Please set your GROQ_API_KEY to continue.")


# === ▶ Step 2: Display Form IF Questions Exist in State ===
if st.session_state.questions:
    st.success(f"✅ {len(st.session_state.questions)} Questions Ready! Please answer below.")
    st.markdown("---")
    st.subheader("📝 Please answer the following survey:")

    # === 📄 FORM ===
    with st.form("survey_form"):
        # Static Demographic Questions
        gender = st.radio("1. What is your gender?", ["Male", "Female", "Other", "Prefer not to say"])
        age_group = st.selectbox("2. What is your age group?", ["<18", "18–35", "36–60", "60+"])
        location = st.text_input("3. Where are you located? (e.g., City, Country)")

        # LLM-Generated Questions from session_state
        user_answers = {}
        for idx, q in enumerate(st.session_state.questions, start=1):
            user_answers[q] = st.text_area(f"{idx + 3}. {q}", key=f"q_{idx}") # Use st.text_area for longer answers

        submitted = st.form_submit_button("📤 Submit Survey")
        if submitted:
            # Combine data
            all_data = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "topic": topic,
                "gender": gender,
                "age_group": age_group,
                "location": location,
            }
            all_data.update(user_answers)

            # Save to CSV
            try:
                df = pd.DataFrame([all_data])
                file_path = "survey_responses.csv"
                if os.path.exists(file_path):
                    df.to_csv(file_path, mode="a", header=False, index=False)
                else:
                    df.to_csv(file_path, index=False)

                st.success("🎉 Thank you! Your survey response has been saved.")
                # Clear questions from state to reset the app for a new survey
                del st.session_state.questions
                st.rerun() # Rerun to hide the form and show the initial state
            except Exception as e:
                st.error(f"Failed to save your response: {e}")