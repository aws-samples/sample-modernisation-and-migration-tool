import streamlit as st

col1, col2 = st.columns(2)
with col1:
    with st.expander("AI generated output"):
        st.code(st.session_state["llm_response"], language=translation_language)

with col2:
    with st.expander("Human generated output"):
        val_file = st.file_uploader("uplad your comparison file here:")
        validation_yaml = bucket.Object(f"workflows/{chosen_workflow}/workflow.yaml").get()["Body"].read().decode()
        # validation_yaml = None
        st.code(validation_yaml, language=translation_language)

if st.button(":writing_hand: Calculate Similarity"):
    with st.spinner("Calculating..."):
        st.session_state["similarity"] = run_similarity(st.session_state["llm_response"], validation_yaml)
        st.info(st.session_state["similarity"])
