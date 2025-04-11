import logging
import subprocess
import sys

LOGGER = logging.Logger("Validator", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)


def validate_file(validator_file, file_name):
    res = subprocess.run(
        ["python", "-m", "./", f"{validator_file}", f"streamlit/converted_files/{file_name}"],
        capture_output=True,
    )
    LOGGER.info(res)
    if (
        res.returncode == 0
        or """ValueError("Workspace name can't be empty when not astro!")"""
        in res.stderr.decode("utf-8").split("raise")[-1]
    ):
        return "The YAML file has been validated and has no errors"
    return res.stderr.decode("utf-8")
