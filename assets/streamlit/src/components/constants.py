# main page placeholder text
PLACEHOLDER_TEXT = "Please **upload a csv** for your time series data"

# tooltip for file uploader
UPLOADER_TOOLTIP = """
## Please only upload one :blue[CSV] file
"""

# tooltip for sorted flag
SORT_TOOLTIP = """Uncheck this option to process data in :blue[reverse] order
"""

# tooltip for dated flag
DATE_TOOLTIP = """Check this option if the first column contains date, datetime, or other temporal data. Otherwise a default index will be given."""

# tooltip for user code
USER_CODE_TOOLTIP = """## Your code will be used :red[**directly**] to aggregate time series data.
## Please ensure the correctness of your code."""

# user prompt text
TS_USER_PROMPT = """You are an AI assistant who is expert in analysis of time series data. You are given the following instructions:
<instruction>
Your task is to write a descriptive, specific and detailed summary of the time series pattern based on the time series data provided as a table. The summary MUST emphasize the following:
- the general trend of the time series
- irregular movements and notable patterns,
- descriptions on the key stats provided

Irregular movements can include increases or decreases that are not consistent with the overall trend, or sudden changes.
The summary MUST include three subsections: Key Facts, Description, and Observation.
In Key Facts subsection, provide several bullet points that summarize the key facts regarding the general trend, irregular movements, and the key stats values.
In Description subsection, provide one paragraph with up to five sentences. Description should describes those facts and the patterns in more detail. 
In Observation subsection, clearly state the key statistics value, and comment on whether unusual spikes or dips in the time series are truly irregularities or simply natural short-term variations, when compared to the key statistics computed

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
"""
