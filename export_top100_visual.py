import ast
import math
import os
import pandas as pd

INPUT_FILE = "output/boykotdedektifi_messages.csv"
OUTPUT_FILE = "output/visual_top100.csv"


def parse_reactions(value):
    if pd.isna(value) or value in ("", "None", None):
        return {}

    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, dict):
            return parsed
        return {}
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
    if not reactions_dict:
        return 0

    total = 0
    for value in reactions_dict.values():
        try:
            total += int(value)
        except Exception:
            pass

    return total


def get_reaction_family(reaction):
    r = str(reaction).strip()

    if r in ["❤", "❤️", "💙", "💚", "💛", "💜"]:
        return "heart"

    if r == "🔥":
        return "fire"

    if r == "👍":
        return "thumbs_up"

    if r == "👎":
        return "thumbs_down"

    if r in ["😭", "😢", "😔", "😞"]:
        return "sad"

    if r == "🤔":
        return "thinking"

    if r == "💯":
        return "hundred"

    if r == "🍌":
        return "banana"

    if r in ["😡", "🤬"]:
        return "angry"

    if r in ["😂", "🤣"]:
        return "laugh"

    if r in ["😱", "😮", "😯"]:
        return "shock"

    if r == "none" or r == "":
        return "none"

    return "other"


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

    # Convert raw columns to clean numeric values
    df["views"] = pd.to_numeric(df["message_views"], errors="coerce").fillna(0)
    df["forwards"] = pd.to_numeric(df["message_forwards"], errors="coerce").fillna(0)

    # Extract reactions
    df["reactions_dict"] = df["reactions"].apply(parse_reactions)
    df["dominant_reaction"] = df["reactions_dict"].apply(get_dominant_reaction)
    df["reaction_total"] = df["reactions_dict"].apply(get_reaction_total)
    df["reaction_family"] = df["dominant_reaction"].apply(get_reaction_family)

    # Keep only the 100 most forwarded messages
    df = df.sort_values("forwards", ascending=False).head(100).copy()

    # Visual mappings
    df["size_value"] = scale_log(df["views"], 18, 95).round(2)
    df["strength_value"] = scale_log(df["reaction_total"], 0.20, 1.00).round(3)
    df["pulse_value"] = scale_log(df["forwards"], 0.50, 2.80).round(3)

    visual_df = df[
        [
            "message_id",
            "views",
            "forwards",
            "reaction_total",
            "dominant_reaction",
            "reaction_family",
            "size_value",
            "strength_value",
            "pulse_value",
        ]
    ].copy()

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    visual_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print(f"Saved {len(visual_df)} rows to {OUTPUT_FILE}")
    print(visual_df.head())
    print(visual_df["reaction_family"].value_counts())


if __name__ == "__main__":
    main()