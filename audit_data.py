import pandas as pd

df = pd.read_csv("output/visual_top100.csv")

print("\nCOLUMNS:")
print(df.columns)

print("\nREACTION FAMILY COUNTS:")
print(df["reaction_family"].value_counts())

print("\nDOMINANT REACTION COUNTS:")
print(df["dominant_reaction"].value_counts())

print("\nTOP 20 FORWARDED MESSAGES:")
print(
    df[
        [
            "message_id",
            "views",
            "forwards",
            "reaction_total",
            "dominant_reaction",
            "reaction_family",
        ]
    ].head(20)
)