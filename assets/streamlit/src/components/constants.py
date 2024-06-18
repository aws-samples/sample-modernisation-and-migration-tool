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

MAX_ATTRIBUTES = 50
MAX_INSTRUCTIONS = 10
MAX_DOCS = 50
MAX_FEW_SHOTS = 50

MAX_CHARS_DOC = 500_000
MAX_CHARS_NAME = 100
MAX_CHARS_DESCRIPTION = 100_000
MAX_CHARS_FEW_SHOTS_INPUT = 100_000
MAX_CHARS_FEW_SHOTS_OUTPUT = 100_000

DEFAULT_ATTRIBUTES = 1
DEFAULT_DOCS = 1
DEFAULT_FEW_SHOTS = 1
DEFAULT_INSTRUCTIONS = 1

GENERATED_QRCODES_PATH = "tmp/"

SUPPORTED_EXTENSIONS = [
    "txt",
    "pdf",
    "png",
    "jpg",
    "tiff",
    "docx",
    "doc",
    "ppt",
    "pptx",
    # "xls",
    # "xlsx",
    "html",
    "htm",
    "md",
]
