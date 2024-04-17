import uuid

import streamlit as st
from streamlit_tags import st_tags

NAME_SUGGESTIONS = [
    "Average",
    "Mean",
    "Min",
    "Max",
    "Std. Dev.",
    "7d Moving Average",
    "7d Cumulative Std Dev",
    "Standardization",
    "Normalization",
    "30d Moving Average Pct Change",
    "30d Moving Average Diff",
]

CODE_SUGGESTIONS = [
    "lambda x: x.mean()",
    "lambda x: x.min()",
    "lambda x: x.max()",
    "lambda x: x.std()",
    "lambda x: x.rolling(7).mean()",
    "lambda x: x.expanding(7).std()",
    "lambda x: (x-x.mean())/x.std()",
    "lambda x: (x-x.min())/(x.max()-x.min())",
    "lambda x: x.rolling(30).mean().pct_change()",
    "lambda x: x.rolling(30).mean().diff()",
]
PROMPT_SUGGESTIONS = [
    "Average of the time series",
    "Minimum value of the time series",
    "Maximum value of the time series",
    "Standard deviation of the time series",
    "7-day moving average of the time series",
    "7-day cumulative standard deviation of the time series",
    "Standardization of the time series",
    "Normalization of the time series",
    "30-day moving average percentage change of the time series",
    "30-day moving average nominal change of the time series",
]


def add_row():
    element_id = uuid.uuid4()
    st.session_state["rows"].append(str(element_id))


def remove_row(row_id):
    st.session_state["rows"].remove(str(row_id))


# {"id": "", "name": "Average", "code": "pd.mean()", "prompt": "Average of time series"}


def generate_row(row_id: int) -> dict:
    """
    function to show, generate and capture user's input for key stats function

    Parameters
    ----------
    row_id : int
        row index to create st tags to capture user input

    Returns
    -------
    dict
        a dictionary containing user's input for the key stats name, code and corresponding text prompt
    """
    row_container = st.empty()
    row_columns = row_container.columns((1, 2, 3, 1))
    with row_columns[0]:
        row_name = st_tags(
            label="",
            text="Edit & Press Enter",
            suggestions=NAME_SUGGESTIONS,
            maxtags=1,
            key=f"name_{row_id}",
        )
    with row_columns[1]:
        row_code = st_tags(
            label="",
            text="Edit & Press Enter",
            suggestions=CODE_SUGGESTIONS,
            maxtags=1,
            key=f"code_{row_id}",
        )
    with row_columns[2]:
        row_prompt = st_tags(
            label="",
            text="Edit & Press Enter",
            suggestions=PROMPT_SUGGESTIONS,
            maxtags=1,
            key=f"prompt_{row_id}",
        )
    row_columns[3].button("🗑️", key=f"del_{row_id}", on_click=remove_row, args=[row_id])
    return {"name": row_name, "code": row_code, "prompt": row_prompt}
