import streamlit as st

st.set_page_config(
    page_title="AI Smart Study Assistant",
    page_icon="📚",
    layout="centered"
)

st.title("📚 AI Smart Study Assistant")
st.write("Your personal companion for smarter learning!")

st.divider()

st.subheader("Create Your Study Plan")

subject = st.text_input("Enter your subject")
topic = st.text_input("Enter your topic")

if st.button("Generate Study Plan"):

    if subject.strip() == "" or topic.strip() == "":
        st.warning("Please enter both subject and topic.")

    else:
        st.success("Your study plan is ready!")

        st.subheader("📖 Your Study Tasks")

        st.write("1. Understand the topic - 15 minutes")
        st.write("2. Read important concepts - 15 minutes")
        st.write("3. Revise your notes - 10 minutes")
        st.write("4. Practise questions - 20 minutes")

        st.divider()

        st.subheader("✍️ Practice Questions")

        st.write(f"1. Define {topic}.")
        st.write(f"2. Explain the important concepts of {topic}.")
        st.write(f"3. What are the applications of {topic}?")

        st.info(f"Subject: {subject}")