import ast
import math
import os
import pandas as pd

INPUT_FILE = "output/boykotdedektifi_messages.csv"
OUTPUT_FILE = "output/visual_messages.csv"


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

def get_dominant_reaction(reactions_dict):
    if not reactions_dict:
        return "none"

    try:
        key = max(reactions_dict.items(), key=lambda x: x[1])[0]

        # Extract emoji cleanly
        if "emoticon='" in key:
            return key.split("emoticon='")[1].split("'")[0]

        return str(key)
    except Exception:
        return "none"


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

    # Basic numeric columns
    df["views"] = pd.to_numeric(df["message_views"], errors="coerce").fillna(0)
    df["forwards"] = pd.to_numeric(df["message_forwards"], errors="coerce").fillna(0)

    # Time column for animation order
    df["message_datetime"] = pd.to_datetime(df["message_datetime"], errors="coerce")
    df = df.dropna(subset=["message_datetime"]).copy()
    df = df.sort_values("message_datetime").reset_index(drop=True)

    # Reactions
    df["reactions_dict"] = df["reactions"].apply(parse_reactions)
    df["dominant_reaction"] = df["reactions_dict"].apply(get_dominant_reaction)

    # Visual mappings:
    # views -> base size
    df["size_value"] = scale_log(df["views"], 6, 60).round(2)

    # forwards -> opacity + pulse intensity
    df["alpha_value"] = scale_log(df["forwards"], 10, 90).round(2)
    df["pulse_value"] = scale_log(df["forwards"], 0.15, 2.0).round(3)

    # Spatial seeds for Processing
    df["x_seed"] = (
        pd.to_numeric(df["message_id"], errors="coerce").fillna(0) * 37
    ) % 1000

    df["y_seed"] = (
        pd.to_numeric(df["message_id"], errors="coerce").fillna(0) * 91
    ) % 1000

    # Animation timing
    df["reveal_index"] = df.index
    df["minute_value"] = df["message_datetime"].dt.minute.fillna(0).astype(int)
    df["hour_value"] = df["message_datetime"].dt.hour.fillna(0).astype(int)

    visual_df = df[
        [
            "message_id",
            "message_datetime",
            "views",
            "forwards",
            "dominant_reaction",
            "size_value",
            "alpha_value",
            "pulse_value",
            "x_seed",
            "y_seed",
            "reveal_index",
            "minute_value",
            "hour_value",
        ]
    ].copy()

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    visual_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print(f"Saved {len(visual_df)} rows to {OUTPUT_FILE}")
    print(visual_df.head())
    print(visual_df.columns)


if __name__ == "__main__":
    main()