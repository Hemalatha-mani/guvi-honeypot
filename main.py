from fastapi import FastAPI, Header, HTTPException
import requests
import re

app = FastAPI()
@app.get("/")
def root():
    return {"message": "HoneyPot API is running"}

# 🔐 You create this API key
API_KEY = "guvi-honeypot-2026"

# 🌐 GUVI Final Callback URL
GUVI_CALLBACK_URL = "https://hackathon.guvi.in/api/updateHoneyPotFinalResult"

# 🧠 In-memory session store (simple)
sessions = {}

# -------------------------
# Helper functions
# -------------------------

def detect_scam(message: str):
    keywords = ["urgent", "blocked", "verify", "upi", "account", "payment"]
    found = [k for k in keywords if k in message.lower()]
    return len(found) > 0, found


def extract_intelligence(message: str):
    upi = re.findall(r"\b\w+@\w+\b", message)
    links = re.findall(r"https?://\S+", message)
    phones = re.findall(r"\+91\d{10}", message)

    return {
        "bankAccounts": [],
        "upiIds": upi,
        "phishingLinks": links,
        "phoneNumbers": phones,
        "suspiciousKeywords": []
    }


def send_final_callback(session_id, total_msgs, intelligence):
    payload = {
        "sessionId": session_id,
        "scamDetected": True,
        "totalMessagesExchanged": total_msgs,
        "extractedIntelligence": intelligence,
        "agentNotes": "Scammer used urgency and payment redirection"
    }
    print("✅ Sending callback to GUVI:", payload)

    requests.post(
        GUVI_CALLBACK_URL,
        json=payload,
        headers={"Content-Type": "application/json"}
    )


# -------------------------
# API Endpoint
# -------------------------

@app.post("/honeypot")
def honeypot_api(
    data: dict,
    x_api_key: str = Header(None)
):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")

    session_id = data.get("sessionId", "default-session")
    message = data.get("message", "")

    if session_id not in sessions:
        sessions[session_id] = {
            "messages": [],
            "scamDetected": False,
            "intelligence": {
                "bankAccounts": [],
                "upiIds": [],
                "phishingLinks": [],
                "phoneNumbers": [],
                "suspiciousKeywords": []
            }
        }

    session = sessions[session_id]
    session["messages"].append(message)

    # 🔍 Detect scam
    scam, keywords = detect_scam(message)

    if scam:
        session["scamDetected"] = True
        session["intelligence"]["suspiciousKeywords"].extend(keywords)

        extracted = extract_intelligence(message)
        for key in extracted:
            session["intelligence"][key].extend(extracted[key])

    # 🛑 End condition (simple)
    if session["scamDetected"] and len(session["messages"]) >= 5:
        send_final_callback(
            session_id,
            len(session["messages"]),
            session["intelligence"]
        )

        return {
            "is_scam": True,
            "agent_status": "COMPLETED",
            "engagement_metrics": {
                "conversation_turns": len(session["messages"])
            },
            "extracted_intelligence": session["intelligence"]
        }

    # 🤖 Agent continues conversation
    return {
        "is_scam": session["scamDetected"],
        "agent_status": "ACTIVE",
        "reply": "I am confused. Can you explain again?",
        "conversation_turn": len(session["messages"])
    }
    