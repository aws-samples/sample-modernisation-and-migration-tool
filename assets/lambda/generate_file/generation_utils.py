def clean_response(text: str, l_delimiter: str, r_delimeter: str) -> str:
    """
    Clean llmm response to only extract meaningful answer

    Parameters
    ----------
    text : str
        full llm response
    l_delimiter : str
        left delimiter to split the text
    r_delimeter : str
        right delimiter to split the text

    Returns
    -------
    str
        clean string
    """
    try:
        text = text.split(l_delimiter, 1)[1].rsplit(r_delimeter, 1)[0].strip()
    except Exception:
        text = text.strip()

    return text
