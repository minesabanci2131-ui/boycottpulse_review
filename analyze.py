import pandas as pd

df = pd.read_csv("output/boykotdedektifi_messages.csv")

print(df.head())
print(df.columns)


df['message_datetime'] = pd.to_datetime(df['message_datetime'])

df['date'] = df['message_datetime'].dt.date

messages_per_day = df.groupby('date').size()

print(messages_per_day)