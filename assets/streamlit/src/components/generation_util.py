from collections import defaultdict

import streamlit as st

VARS_STR = [
    "llm_code_response",
    "input_code",
    "input_language",
    "output_language",
    "code_uploader_key",
    "input",
    "output",
]
VARS_LIST = []
VARS_OBJ = []
VARS_COUNTER = []
VARS_BOOL = []
VARS_DICT = []
VARS_DEFAULT_DICT = []
VARS_INT = [
    "num_few_shots",
]


def sheet_change() -> None:
    """
    Reset session state when sheet changes
    """
    st.session_state["generate_response"] = {}


def init_session_vars() -> None:
    """
    Initialize streamlit session variables
    """
    counter_step = 100000
    for var in VARS_STR:
        st.session_state.setdefault(var, "")
    for var in VARS_BOOL:
        st.session_state.setdefault(var, False)
    for var in VARS_OBJ:
        st.session_state.setdefault(var, None)
    for var in VARS_LIST:
        st.session_state.setdefault(var, [])
    for var in VARS_DICT:
        st.session_state.setdefault(var, {})
    for var in VARS_DEFAULT_DICT:
        st.session_state.setdefault(var, defaultdict(list))
    for var in VARS_INT:
        st.session_state.setdefault(var, 0)
    for var in VARS_COUNTER:
        st.session_state[var] = counter_step
        counter_step *= 2


def clear_results() -> None:
    """
    Clear session results
    """

    for var in VARS_STR:
        st.session_state[var] = ""
    for var in VARS_BOOL:
        st.session_state[var] = False
    for var in VARS_OBJ:
        st.session_state[var] = None
    for var in VARS_LIST:
        st.session_state[var] = []
    for var in VARS_DICT:
        st.session_state[var] = {}
    for var in VARS_DEFAULT_DICT:
        st.session_state[var] = defaultdict(list)
    for var in VARS_INT:
        st.session_state[var] = 0
    for var in VARS_COUNTER:
        st.session_state[var] += 1
