"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Helper functions with Streamlit UI elements
"""

import components.authenticate as authenticate
import components.genai_api as genai_api
import streamlit as st


def show_empty_container(height: int = 100) -> st.container:
    """
    Display empty container to hide UI elements below while thinking

    Parameters
    ----------
    height : int
        Height of the container (number of lines)

    Returns
    -------
    st.container
        Container with large vertical space
    """
    empty_placeholder = st.empty()
    with empty_placeholder.container():
        st.markdown("<br>" * height, unsafe_allow_html=True)
    return empty_placeholder


def show_summary(document_id, idx: int) -> None:
    """
    Show a button that generates document summary on click

    Parameters
    ----------
    document_id : str
        Adosea document_id
    idx : int
        ID of the document to generate unique button ID
    """

    button_gen_summary = st.button(
        label=":scroll: Summarize reference",
        key=f"summary_{idx}",
    )
    if button_gen_summary:
        with st.spinner("Generating summary..."):
            vertical_space = show_empty_container()
            summary = genai_api.invoke_summary(
                document_id=document_id,
                model_id=st.session_state["model_id"],
                endpoint_configs=st.session_state["endpoint_configs"],
                answer_length=st.session_state["answer_length"],
                temperature=st.session_state["temperature"],
                access_token=st.session_state["access_token"],
                prompt_version=st.session_state["selected_prompt"]["SUMMARY"][
                    st.session_state["model_id"]
                ],
            )
            vertical_space.empty()
            st.markdown(
                f"<div style='text-align: justify'><b> Summary:</b> {summary} </div>",
                unsafe_allow_html=True,
            )


def show_cover(
    title: str,
    description: str,
    image_url: str,
    max_width: str = "100%",
    text_color: str = "#FFFFFF",
) -> None:
    """
    Display cover image with title & description

    Parameters
    ----------
    title : str
        Title to display over the image (upper part)
    description : str
        Description to display over the image (lower part)
    image_url : str
        URL to the cover image
    max_width : str
        Maximum width of the cover image
    text_color : str
        Code of the title & description font color
    """

    html_code = f"""
    <div class="container" align="center">
    <img src={image_url} alt="Cover" style="max-width:{max_width};">
    <div style="position: absolute; top: 8px; left: 32px; font-size: 3rem; font-weight: bold; color: {text_color}" align="center">{title}</div>
    <div style="position: absolute; bottom: 8px; left: 32px; font-size: 1.5rem; color: {text_color}" align="center">{description}</div>
    </div>
    """  # noqa: E501

    st.markdown(
        html_code,
        unsafe_allow_html=True,
    )


def show_footer() -> None:
    """
    Show footer with "Sign out" button and copyright
    """

    st.markdown("---")
    footer_col1, footer_col2 = st.columns(2)

    # log out button
    with footer_col1:
        st.button("Sign out", on_click=authenticate.sign_out)

    # copyright
    with footer_col2:
        st.markdown(
            "<div style='text-align: right'> © 2023 Amazon Web Services </div>",
            unsafe_allow_html=True,
        )
