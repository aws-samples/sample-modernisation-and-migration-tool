import logging
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

LOGGER = logging.Logger("Email-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)


def plot_log_scale(df: pd.DataFrame) -> bool:
    """
    _summary_

    Parameters
    ----------
    df : pd.DataFrame
        _description_

    Returns
    -------
    bool
        _description_
    """
    median_list = np.log(df.median(numeric_only=True)).dropna()
    max_median = max(median_list)
    min_median = min(median_list)
    return (max_median - min_median) > 2


def plot_line(ts_df: pd.DataFrame, ylabel: str, title: str) -> None:
    """
    function to draw line plot

    Parameters
    ----------
    ts_df : pd.DataFrame
        input dataframe
    ylabel : str
        label name for y-axis
    title : str
        title of the line plot
    """
    # price movement plots
    cols = ts_df.columns.values
    t_col = cols[0]
    ts_price_df = ts_df[cols]
    plot = st.line_chart(ts_price_df, x=t_col, height=350)
    fig = plt.figure(figsize=(8, 4))
    scale_name = "linear"
    if plot_log_scale(ts_price_df):
        scale_name == "log"
        LOGGER.log(logging.DEBUG, ("Plotting on the log scale"))
    # plt.yscale(scale_name)
    for idx, col in enumerate(sorted(ts_price_df.columns[1:])):
        plt.yscale(scale_name)
        plt.plot(
            ts_price_df[t_col],
            ts_price_df[col],
            label=col,
        )
        plt.xlabel(t_col)
        plt.ylabel(ylabel)
        plt.title(title)
        plt.xticks(rotation=90)
        plt.legend(loc="upper left")
        plt.tight_layout()
        fig.savefig("ts_line_plot.png")


def plot_bar(ts_df: pd.DataFrame, ylabel: str, title: str) -> None:
    """
    function to draw bar plot

    Parameters
    ----------
    ts_df : pd.DataFrame
        input dataframe
    ylabel : str
        label name for y-axis
    title : str
        title of the bar plot
    """
    # trading volume plots
    cols = ts_df.columns.values
    t_col = cols[0]
    ts_volume_df = ts_df[cols]
    st.bar_chart(ts_volume_df, x=t_col, height=350)
    fig = plt.figure(figsize=(8, 4))
    x = np.arange(len(ts_volume_df[t_col]))
    width = 0.25
    multiplier = 0
    scale_name = "linear"
    if plot_log_scale(ts_volume_df):
        scale_name == "log"
        LOGGER.log(logging.DEBUG, ("Plotting on the log scale"))
    plt.yscale(scale_name)
    for idx, col in enumerate(sorted(ts_volume_df.columns[1:])):
        offset = width * multiplier
        plt.bar(x + offset, ts_volume_df[col], width, label=col)
        multiplier += 1
    plt.xlabel(t_col)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.xticks(ticks=x, labels=ts_volume_df[t_col].tolist(), rotation=90)
    plt.legend(loc="upper left")
    plt.tight_layout()
    fig.savefig("ts_bar_plot.png")
