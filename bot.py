
import asyncio
from telethon import TelegramClient, events
from telethon.tl.types import User
import time
import os
import hashlib
from collections import deque
from datetime import datetime

# -----------------------
# CONFIG
# -----------------------
api_id = 28007367
api_hash = "8f7012723a2266b2255b5d2ca194e8dc"
phone_number = "+19793295648"

forward_to_group = -1003153858948

KEYWORDS = [
    "rewards","claim","stake","unstake","swap","error","issue","problem","help",
    "solution","rpc","drained","metamask","wallet","trustwallet","rabby","connection",
    "connect","bridge","bridging","swapping","exchange","migrate","v1","v2","contract",
    "airdrop","withdraw","vesting","pool","delay","migration","staking","drainer",
    "connecting","withdrawal","bug","please","admin","yield","yielding"
]
KEYWORDS = [k.lower() for k in KEYWORDS]

USER_MAX = 6
USER_WINDOW = 60

DUP_TTL = 3600
DUP_MAX = 6

client = TelegramClient("bot_sessions", api_id, api_hash)

user_times = {}
msg_hash = {}
last_cleanup = time.time()

def normalize(text: str):
    if not text:
        return ""
    t = text.lower().replace("\u200b","").replace("\ufeff","")
    return " ".join(t.split())

def text_hash(text):
    return hashlib.sha256(normalize(text).encode()).hexdigest()

async def forward(event):
    global last_cleanup

    if time.time() - last_cleanup > 300:
        now = time.time()
        dead = [h for h,v in msg_hash.items() if now - v["ts"] > DUP_TTL]
        for h in dead:
            del msg_hash[h]
        last_cleanup = now

    text = (event.raw_text or "").strip()
    if not text:
        return

    lower = normalize(text)
    if not any(k in lower for k in KEYWORDS):
        return

    sender = await event.get_sender()
    if isinstance(sender, User) and sender.bot:
        return

    uid = sender.id if sender else event.chat_id

    now = time.time()
    dq = user_times.get(uid, deque())
    dq.append(now)
    user_times[uid] = dq

    while dq and now - dq[0] > USER_WINDOW:
        dq.popleft()

    if len(dq) > USER_MAX:
        return

    h = text_hash(text)
    entry = msg_hash.get(h)
    if entry:
        entry["count"] += 1
        entry["ts"] = now
        if entry["count"] > DUP_MAX:
            return
    else:
        msg_hash[h] = {"count": 1, "ts": now}

    try:
        chat = await event.get_chat()
        group_name = getattr(chat, "title", "Unknown Group")
    except:
        group_name = "Unknown Group"

    if event.chat_id and str(event.chat_id).startswith("-100"):
        cid = str(event.chat_id).replace("-100","")
        link = f"https://t.me/c/{cid}/{event.id}"
    else:
        link = "(no link)"

    dt = datetime.now()
    date = dt.strftime("%Y-%m-%d")
    time_str = dt.strftime("%H:%M")

    bold_msg = f"""
**□■■■□■■■□■■■□■■■□
  🎟️ New Ticket Report 🎟️
□■■■□■■■□■■■□■■■□
========================
🤵‍♂️ : @{sender.username if sender and sender.username else "Unknown"}
💬 : {group_name}
🔗 : {link}
========================
 《《《 Ticket Details 》》》
========================

{text}

========================
□■■■□■■■□■■■□■■■□
🗓️ {date}   ⏰ {time_str}**
"""

    try:
        target = await client.get_entity(forward_to_group)
        await client.send_message(target, bold_msg, parse_mode='markdown')
    except Exception as e:
        print("Forward error:", e)

async def main():
    await client.start(phone=phone_number)
    client.add_event_handler(forward, events.NewMessage)
    print("Bot running...")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
