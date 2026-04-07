#!/usr/bin/env python3
"""
PantryBot — Slack integration for pantry occupancy.
Triggered by @PantryBot mentions, queries LLM for a creative response.
"""

import os, json
from slack_bolt            import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from llm_client            import ask_llm

SLACK_BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
SLACK_APP_TOKEN = os.environ["SLACK_APP_TOKEN"]
STATE_FILE      = "/tmp/pantry_state.json"

app = App(token=SLACK_BOT_TOKEN)

def read_state() -> dict:
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"count": 0, "avg_conf": 0.0,
                "last_updated": "system just started", "detections": []}

@app.event("app_mention")
def handle_mention(event, say, client):
    user    = event["user"]
    raw     = event.get("text", "")
    channel = event["channel"]
    ts      = event["ts"]

    # Strip the bot @mention tag from message text
    question = " ".join(
        w for w in raw.split() if not w.startswith("<@")
    ).strip() or "how many people are in the pantry?"

    # Show hourglass reaction while LLM is running (takes 10-15s)
    try:
        client.reactions_add(channel=channel, name="hourglass_flowing_sand", timestamp=ts)
    except Exception:
        pass

    state    = read_state()
    response = ask_llm(
        question     = question,
        count        = state["count"],
        avg_conf     = state["avg_conf"],
        last_updated = state.get("last_updated", "unknown")
    )

    # Remove hourglass, post reply
    try:
        client.reactions_remove(channel=channel, name="hourglass_flowing_sand", timestamp=ts)
    except Exception:
        pass

    say(f"<@{user}> {response}")

if __name__ == "__main__":
    print("[slack-bot] 🤖 PantryBot is online!")
    SocketModeHandler(app, SLACK_APP_TOKEN).start()