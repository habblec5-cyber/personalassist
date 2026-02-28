from datetime import datetime

LOG_FILE = "activity.log"

def log(text: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {text}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def log_control(action: str):
    log(f"CONTROL: {action}")

def log_dm(sender_id, sender_name, message):
    log(f"DM from {sender_name} ({sender_id}): {message}")