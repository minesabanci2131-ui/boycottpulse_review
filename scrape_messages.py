import asyncio
import sys
import os
import pandas as pd

if sys.platform in ("win32", "darwin"):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

from logic import retrieve_and_save_channel_messages
from config import app_name, api_id, api_hash, INPUT_DIR


if __name__ == "__main__":
    seed_list_name = "channels"
    my_input_csv = os.path.join(INPUT_DIR, f"{seed_list_name}.csv")
    channel_df = pd.read_csv(my_input_csv)
    channel_names = list(set([x.lower() for x in list(channel_df["handle"])]))

    for channel_name in channel_names:
        retrieve_and_save_channel_messages(channel_name, app_name, api_id, api_hash)