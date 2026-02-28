from telethon import TelegramClient, events
from telethon.tl.types import User
from datetime import datetime
import asyncio

from config import api_id, api_hash, session_name, CONTROL_GROUP_ID
from modules.state_manager import load_state, save_state
from modules.logger import log, log_control, log_dm

client = TelegramClient(session_name, api_id, api_hash)
state = load_state()

# ===============================
# CONFIG
# ===============================
URGENT_KEYWORDS = ["urgent", "penting", "tolong", "darurat"]

summary_buffer = []

replied_users = set()
urgent_used_users = set()
user_locks = {}


# ===============================
# CONTROL GROUP (ON / OFF + SUMMARY)
# ===============================
@client.on(events.NewMessage(chats=CONTROL_GROUP_ID))
async def control_handler(event):
    me = await client.get_me()

    if event.sender_id != me.id:
        return

    text = event.raw_text.lower().strip()

    if text == "#bot off":
        state["bot_on"] = False
        save_state(state)
        log_control("BOT OFF")
        await event.reply("🤖 Bot dimatikan")

    elif text == "#bot on":
        state["bot_on"] = True
        save_state(state)
        log_control("BOT ON")
        await event.reply("🤖 Bot diaktifkan")

    elif text == "#summary":
        if not summary_buffer:
            await event.reply("📭 belum ada chat masuk.")
            return

        msg = "📌 RINGKASAN CHAT MASUK\n\n"
        msg += "\n".join(summary_buffer)

        await event.reply(msg)
        summary_buffer.clear()


# ===============================
# DM HANDLER (ORANG SAJA)
# ===============================
@client.on(events.NewMessage(incoming=True))
async def dm_handler(event):

    if not event.is_private:
        return

    sender = await event.get_sender()

    if not isinstance(sender, User):
        return
    if sender.bot:
        return

    me = await client.get_me()
    if sender.id == me.id:
        return

    if not state.get("bot_on", True):
        return

    text_lower = event.raw_text.lower()

    # ===============================
    # URGENT (1x)
    # ===============================
    if any(word in text_lower for word in URGENT_KEYWORDS):
        if sender.id in urgent_used_users:
            return

        urgent_used_users.add(sender.id)

        log_dm(sender.id, sender.first_name, "[URGENT] " + event.raw_text)

        summary_buffer.append(
            f"🚨 {sender.first_name}: {event.raw_text}"
        )

        await event.reply(
            "⚠️ pesannya aku tangkap sebagai *urgent* ya.\n"
            "aku langsung sampein ke si geulis sekarang 🙏"
        )

        await client.send_message(
            CONTROL_GROUP_ID,
            f"🚨 URGENT MESSAGE\n"
            f"Dari: {sender.first_name} ({sender.id})\n"
            f"Pesan: {event.raw_text}"
        )
        return

    # ===============================
    # NORMAL MODE (1x)
    # ===============================
    if sender.id in replied_users:
        return

    if sender.id not in user_locks:
        user_locks[sender.id] = asyncio.Lock()

    lock = user_locks[sender.id]
    if lock.locked():
        return

    replied_users.add(sender.id)

    log_dm(sender.id, sender.first_name, event.raw_text)

    summary_buffer.append(
        f"💬 {sender.first_name}: {event.raw_text}"
    )

    hour = datetime.now().hour
    if 5 <= hour < 11:
        reply = (
            "pagii cendell. ini naci assist, si geulis nya masih bobo. "
            "nnti aku sampe in klo ada pesan.\n\n"
            "kalau ada hal mendesak, cukup ketik *urgent* di pesanmu ya."
        )
    elif 11 <= hour < 18:
        reply = (
            "siang cendell, ad yg bisaa naci assist bantu?\n\n"
            "kalau ada hal mendesak, cukup ketik *urgent* di pesanmu."
        )
    else:
        reply = (
            "malam ndel, pesan ny aku terima. "
            "segera aku sampaikan ke si geulis yaa\n\n"
            "kalau ada hal mendesak, cukup ketik *urgent* di pesanmu."
        )

    async with lock:
        await event.reply(reply)


# ===============================
# RUN
# ===============================
def main():
    log("✅ Userbot aktif & stabil")
    client.run_until_disconnected()


if __name__ == "__main__":
    with client:
        main()