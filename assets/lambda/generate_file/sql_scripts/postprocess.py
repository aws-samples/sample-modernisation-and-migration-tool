"""
Utilities for LLM text postprocessing
"""

from typing import Union


def convert_sql_result_to_df(sql_result):
    """
    Converts SQL to Pandas DF.

    Parameters
    ----------
    text : str
        SQL query response

    Returns
    -------
    A DataFrame
    """
    rows = []
    for raw_row in sql_result:
        columns = raw_row["Data"]
        row = []
        for column in columns:
            try:
                cell = column["VarCharValue"]
            except:
                cell = ""
            cell = cell.replace("1970-01-01", "")
            if cell.endswith(".0"):
                cell = cell[:-2]
            row.append(cell)
        rows.append(row)
    if rows == []:
        return None

    df = {}
    for col in range(len(rows[0])):
        df[rows[0][col]] = [row[col] for row in rows[1:]]
    return df


def parse_sql_from_text(text: str) -> Union[dict, str]:
    """
    Extract tables from the SQL output

    Parameters
    ----------
    text : str
        SQL query response

    Returns
    -------
    dict
        Dict version of the table
    str
        Markdown version of the table
    """

    # get dict version
    output_df = convert_sql_result_to_df(text)

    # get markdown version
    columns = list(output_df.keys())
    num_rows = len(output_df[columns[0]])
    md_table = "| " + " | ".join(columns) + " |\n"
    md_table += "| " + " | ".join(["---"] * len(columns)) + " |\n"
    for i in range(num_rows):
        row = [str(output_df[col][i]) for col in columns]
        md_table += "| " + " | ".join(row) + " |\n"

    return output_df, md_table
