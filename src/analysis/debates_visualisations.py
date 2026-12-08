"""Charts used by the cleaning notebook and the report. Each saves a PNG to results/figures."""
import matplotlib.pyplot as plt
import pandas as pd

from src.utils import config

BLUE, LIGHT, RED = "#2b6cb0", "#90cdf4", "#e53e3e"
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})


def _save(fig, name):
    config.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(config.FIGURES / name)
    return fig


def text_source_by_month(days):
    table = days.pivot_table(index="month", columns="text_source", values="day_id",
                             aggfunc="count", fill_value=0)
    colours = {"API JSON": BLUE, "XML": LIGHT, "no text": RED}
    ax = table.plot(kind="bar", stacked=True, figsize=(10, 4), width=0.8,
                    color=[colours.get(c, "grey") for c in table.columns])
    ax.set_title("Sitting days per month by source of the speech text")
    ax.set_xlabel("")
    ax.set_ylabel("sitting days")
    return _save(ax.figure, "01_text_source_by_month.png")


def short_speeches(words, min_words):
    ax = words.clip(upper=60).plot(kind="hist", bins=60, figsize=(9, 3.5), color=BLUE)
    ax.axvline(min_words, color=RED, linestyle="--")
    ax.text(min_words + 0.5, ax.get_ylim()[1] * 0.9, f"cut-off: {min_words} words", color=RED)
    ax.set_title("Short speeches (lengths above 60 words grouped at 60)")
    ax.set_xlabel("words per speech")
    ax.set_ylabel("speeches")
    return _save(ax.figure, "02_short_interjections.png")


def speech_lengths(words, chunk_words):
    share = (words > chunk_words).mean()
    ax = words.plot(kind="hist", bins=80, logy=True, figsize=(9, 3.5), color=BLUE)
    ax.axvline(chunk_words, color=RED, linestyle="--")
    ax.text(chunk_words * 1.05, ax.get_ylim()[1] * 0.3,
            f"{chunk_words} words\n{share:.0%} of speeches are longer", color=RED)
    ax.set_title("Words per speech (log scale)")
    ax.set_xlabel("words")
    ax.set_ylabel("speeches (log)")
    return _save(ax.figure, "03_speech_length.png")


def clean_overview(chunks, speeches):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    monthly = chunks.assign(month=chunks["date"].str[:7]).pivot_table(
        index="month", columns="house", values="_id", aggfunc="count", fill_value=0)
    monthly.plot(kind="bar", stacked=True, ax=axes[0], width=0.8)
    axes[0].set_title("Clean chunks per month by House")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("chunks")
    top = speeches.groupby("speaker")["words"].sum().sort_values().tail(15)
    top.plot(kind="barh", ax=axes[1], color=BLUE)
    axes[1].set_title("Top 15 speakers by words spoken")
    axes[1].set_xlabel("words")
    axes[1].set_ylabel("")
    return _save(fig, "04_clean_overview.png")


def records_per_step(raw_count, report):
    labels = ["raw sitting days"] + list(report["step"])
    values = [raw_count] + list(report["records_after"])
    ax = pd.Series(values, index=labels).plot(kind="barh", figsize=(9, 4), color=BLUE)
    ax.invert_yaxis()
    ax.set_title("Records after each cleaning step")
    ax.set_xlabel("records")
    for i, v in enumerate(values):
        ax.text(v, i, f" {v:,}", va="center", fontsize=9)
    return _save(ax.figure, "05_records_per_step.png")
