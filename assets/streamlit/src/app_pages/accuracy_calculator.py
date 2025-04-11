import streamlit as st
from components.session_utils import run_similarity

col1, col2 = st.columns(2)
with col1:
    with st.expander("AI generated output"):
        st.code(st.session_state["llm_response"], language=st.session_state["output_language"])

with col2:
    with st.expander("Human generated output"):
        val_file = st.file_uploader("uplad your comparison file here:")
        st.session_state["validation_file"] = val_file.read().decode()
        # validation_yaml = None
        st.code(st.session_state["validation_file"], language=st.session_state["output_language"])

if st.button(":writing_hand: Calculate Similarity"):
    with st.spinner("Calculating..."):
        st.session_state["similarity"] = run_similarity(
            st.session_state["llm_response"], st.session_state["validation_file"]
        )
        st.info(st.session_state["similarity"])
