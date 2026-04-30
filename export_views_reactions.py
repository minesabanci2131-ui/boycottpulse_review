import ast
import math
import os
import pandas as pd

INPUT_FILE = "output/boykotdedektifi_messages.csv"
OUTPUT_FILE = "output/views_reactions_bubbles.csv"


def parse_reactions(value):
    if pd.isna(value) or value in ("", "None", None):
        return {}
    try:
        parsed = ast.literal_eval(value)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def clean_reaction_name(reaction):
    reaction = str(reaction)
    if "emoticon='" in reaction:
        return reaction.split("emoticon='")[1].split("'")[0]
    return reaction.strip()


def get_dominant_reaction(reactions_dict):
    if not reactions_dict:
        return "none"
    try:
        key = max(reactions_dict.items(), key=lambda x: x[1])[0]
        return clean_reaction_name(key)
    except Exception:
        return "none"


def get_reaction_total(reactions_dict):
    total = 0
    for value in reactions_dict.values():
        try:
            total += int(value)
        except Exception:
            pass
    return total


def reaction_family(reaction):
    r = str(reaction).strip()

    if r in ["❤", "❤️", "💙", "💚", "💛", "💜"]:
        return 0  # heart
    if r == "🔥":
        return 1  # fire
    if r == "👍":
        return 2  # thumbs up
    if r == "👎":
        return 3  # thumbs down
    if r in ["😭", "😢", "😔", "😞"]:
        return 4  # sadness
    if r == "🤔":
        return 5  # thinking
    if r == "💯":
        return 6  # hundred
    if r in ["😂", "🤣"]:
        return 7  # laugh
    if r in ["😡", "🤬"]:
        return 8  # angry
    if r == "none" or r == "":
        return 9  # none

    return 10  # other


def scale_log(series, out_min, out_max):
    s = pd.to_numeric(series, errors="coerce").fillna(0).astype(float)
    transformed = s.apply(lambda x: math.log1p(x))

    lo = transformed.min()
    hi = transformed.max()

    if hi == lo:
        return pd.Series([out_min] * len(series), index=series.index)

    return out_min + (transformed - lo) * (out_max - out_min) / (hi - lo)


def main():
    df = pd.read_csv(INPUT_FILE)

    df["views"] = pd.to_numeric(df["message_views"], errors="coerce").fillna(0)

    df["reactions_dict"] = df["reactions"].apply(parse_reactions)
    df["reaction_total"] = df["reactions_dict"].apply(get_reaction_total)
    df["dominant_reaction"] = df["reactions_dict"].apply(get_dominant_reaction)
    df["reaction_family"] = df["dominant_reaction"].apply(reaction_family)

    # Keep messages that have at least some views
    df = df[df["views"] > 0].copy()

    # Optional: top 300 by combined visibility + reaction activity
    df["engagement_score"] = df["views"] + (df["reaction_total"] * 100)
    df = df.sort_values("engagement_score", ascending=False).head(300).copy()

    # Processing-ready values
    df["radius"] = scale_log(df["reaction_total"], 40, 430).round(0).astype(int)
    df["angle"] = [(i * 137) % 360 for i in range(len(df))]
    df["bubble_size"] = scale_log(df["views"], 8, 95).round(0).astype(int)
    df["genre"] = df["reaction_family"].astype(int)

    visual_df = df[["radius", "angle", "bubble_size", "genre"]].copy()

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    visual_df.to_csv(OUTPUT_FILE, index=False, header=False)

    print(f"Saved {len(visual_df)} rows to {OUTPUT_FILE}")
    print(visual_df.head())


if __name__ == "__main__":
    main()