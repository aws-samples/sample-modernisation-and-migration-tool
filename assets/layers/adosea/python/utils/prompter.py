import re


def clean_json(string):
    string = re.sub(",[ \t\r\n]*}", "}", string)

    return string.replace("\n", "")


def remove_last_dot(text: str) -> str:
    if text.endswith("."):
        text = text[:-1]
    return text


def create_email_generation_prompt():
    ### PROMPT

    return """\n\nHuman: You are an AI assistant who is expert in analysis of time series data. You are given the following instructions:
<instruction>
Your task is to write a descriptive, specific and detailed summary of the time series pattern based on the time series data provided as a table.
The summary MUST emphasize the following:
- the general trend of the time series
- irregular movements and notable patterns,
- descriptions on the key stats provided,
- if there are multiple time series, determine which series have approximately the same order of magnitude.
If they are of different orders of magnitude, determine whether they should be plotted on the log scale or linear scale.
Irregular movements can include increases or decreases that are not consistent with the overall trend, or sudden changes.
The summary MUST include two subsections: Key Facts and Description.
In Key Facts subsection, provide several bullet points that summarize the key facts regarding the general trend, irregular movements, and the key stats values.
In Description subsection, provide one paragraph with up to five sentences. Description should describes those facts and the patterns in more detail.
In Observation subsection, comment on the orders of magnitude among the series, and whether they should be plotted on the log scale or linear scale.

The summary MUST focus on the key stats of time series provided, and highlight them specifically.
The summary MUST focus on the most recent changes. Emphasize if there are any unusual patterns in the last few days within the time window.
Only use the data from the time series table and key stats provided below for the summary. Do not include any other information.
</instruction>

You must provide your response in the following format:
<summary>
#### Key Facts
$key_facts

#### Description
$description

#### Observation
$observation
</summary>


Time series data as Markdown table:
<data>
{ts_table}
</data>

Key stats calculated based on the table above:
<stats>
{key_stats}
</stats>
\n\nAssistant:
"""  # noqa: E501
