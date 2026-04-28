import streamlit as st
from groq import Groq
import os
from PyPDF2 import PdfReader
import pandas as pd
from dotenv import load_dotenv
import json
import re

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

st.set_page_config(page_title = "Resume Analyzer", page_icon = "📄", layout= "wide")
st.title("Resume Analyzer")
st.markdown("Upload your resume and get a **Summary, Key Skills, Score and Improvement Sugesttions** ")
uploaded_file = st.file_uploader("Upload your resume", type = ["pdf"])

st.subheader("Job Description")
job_description = st.text_area("Paste the job description", height=50)

if uploaded_file:
    pdf = PdfReader(uploaded_file)
    text = ""
    for page in pdf.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"

    text_clean = re.sub(r"(?<!\n)\n(?!\n)", " ", text)

    col1, col2 = st.columns([1,1])
    with col1:
        st.subheader("Resume Preview")
        st.text_area("Resume Text", value = text_clean, height=400)
    with col2:
        st.subheader("AI Analysis")
        if st.button("Analyse Resume"):
            if not job_description:
               st.warning("Please paste a job description to compare against!")
            else:
               with st.spinner("Analysing resume ..."):
                  prompt = f""" 
                     You are a resume expert.
                     Analyse the following    
                     1. Summary
                     2. List of key skills
                     4  Skills required for the job description but missing in the resume
                     3. Suggestions for improvements to better match the job description
                     5. A score out of 100 based on
                       - skills match (30 points)
                       - Experience & acheivement (30 points)
                       - Clarity and formating (20 points)
                       - Overall impression (20 points)
                    6. Interview probability percentage — based on how well the resume 
                       matches the job description, predict the likelihood (0-100%) 
                       of this candidate being called for an interview. Explain why.
    
                    At the end provide scores in this exact format:
                    Score JSON: {{"skills_match": 0, "experience": 0, "clarity": 0, "overall": 0, "interview_probability": 0}}
                    Resume:
                    {text_clean}  

                    Job description:
                    {job_description}
                """

                  response = client.chat.completions.create(
                    model = "llama-3.3-70b-versatile",
                    messages = [{"role": "user", "content": prompt}],
                    max_tokens = 700
                  )
                  result = response.choices[0].message.content

                  parts = result.split("Score JSON:")
                  analysis_text = parts[0]
                  st.write(analysis_text)

                  if len(parts) > 1:
                    try:
                        score_data = json.loads(parts[1].strip())
                        st.subheader("Score Breakdown")

                        df = pd.DataFrame({
                            "Category": list (score_data.keys()),
                            "Score": list(score_data.values())
                        })

                        st.bar_chart(df.set_index("Category"))
                        st.subheader("Overall Score")
                        total_score = sum(score_data.values())
                        st.progress(min(total_score / 100, 1.0))
                        interview_prob = score_data.get("interview_probability", 0)
                        st.subheader("Interview Probability")
                        st.metric(label="Chance of being called for interview", value=f"{interview_prob}%")
                    except:
                        st.warning("Could not parse score JSON")



