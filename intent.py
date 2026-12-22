"""
Intent check: decides whether a message is small talk or a vehicle question.

Before this, every message went through the full diagnostic pipeline, so "hello"
came back as a LOW-risk diagnostic card. Small talk now gets a short chat reply,
and only vehicle questions reach the agents.

Everything here is rule based, so it is instant and works without an LLM.
"""

import re

GREETING = re.compile(
    r"^\s*(hi+|hey+|hello+|helo|hii+|yo|namaste|namaskar|good\s+(morning|afternoon|evening|night)|"
    r"hey\s+there|hi\s+there|hello\s+there|sup|what'?s\s+up)\b[\s!.,?]*(copilot|bot|there)?[\s!.,?]*$",
    re.IGNORECASE,
)
THANKS = re.compile(
    r"^\s*(thanks?|thank\s+you|thx|ty|ok(ay)?|cool|great|nice|got\s+it|perfect|awesome)\b[\s\w!.,]{0,20}$",
    re.IGNORECASE,
)
BYE = re.compile(r"^\s*(bye|goodbye|see\s+you|good\s+night|tata)\b[\s!.,]*$", re.IGNORECASE)
HELP = re.compile(
    r"(what\s+can\s+you\s+do|how\s+(do|can)\s+i\s+use\s+(you|this)|who\s+are\s+you|what\s+are\s+you|"
    r"^\s*help\s*[!?.]*$|what\s+do\s+you\s+do|how\s+does\s+this\s+work|your\s+features)",
    re.IGNORECASE,
)

# Words that make a message about a vehicle. Partial matches are fine
# ("brak" covers brake, braking, brakes).
VEHICLE_HINTS = [
    "car", "vehicle", "engine", "brak", "tyre", "tire", "wheel", "battery", "fuel", "petrol", "diesel",
    "oil", "coolant", "radiator", "overheat", "smoke", "steam", "light", "warning", "dashboard", "gauge",
    "drive", "driving", "road", "rain", "fog", "snow", "weather", "visibility", "service", "repair",
    "mechanic", "garage", "workshop", "dealer", "tow", "gear", "clutch", "steer", "horn", "wiper",
    "headlight", "indicator", "airbag", "seat belt", "seatbelt", "mileage", "noise", "vibrat", "leak",
    "start", "stall", "ignition", "key", "door", "lock", "window", "mirror", "ac ", " a/c", "air condition",
    "puncture", "flat", "pressure", "speed", "accelerat", "exhaust", "spark", "belt", "filter", "transmission",
    "abs", "hazard", "jump", "charge", "alternator", "trip", "highway", "parking", "reverse", "innova",
    "sound", "clunk", "rattl", "squeak", "squeal", "grind", "knock", "shak", "wobbl", "pull",
    "sunroof", "cruise", "seat", "child", "boot", "trunk", "bonnet", "hood", "lid", "bumper", "suspension",
    "shock", "alignment", "hand brake", "handbrake", "odometer", "speedometer", "rpm", "idle", "overtak",
    "accident", "crash", "jack", "spare", "toyota", "suv", "bike", "scooter", "truck", "music system",
    "bluetooth", "infotainment", "defog", "demist", "cabin", "fan", "heater", "coolant",
    "smell", "burn", "fluid", "drip", "puddle", "flicker", "blink", "beep", "chime",
]

# Backup check: a strong match in the owner's manual also counts as a vehicle question.
# Off-topic text can still score up to about 9, so the bar is set well above that.
MANUAL_SCORE_THRESHOLD = 12.0

GREETING_REPLY = (
    "Hi! I'm your Vehicle Copilot. Tell me what's happening with your car, for example "
    "\"my engine is overheating\" or \"the brake warning light is on\", and I'll check the "
    "owner's manual, the safety risk, the weather and nearby workshops for you."
)
THANKS_REPLY = "You're welcome! Drive safe. Ask me anytime something feels off with your car."
BYE_REPLY = "Goodbye, and drive safe!"
HELP_REPLY = (
    "I'm a multi-agent vehicle assistant. When you describe a problem, a supervisor sends it to "
    "four agents: the manual agent searches the owner's manual, the safety agent rates the risk, "
    "the weather agent checks driving conditions, and the service agent finds nearby workshops. "
    "Try asking about a warning light, a strange noise, a tyre, the battery, or driving in rain."
)
OFF_TOPIC_REPLY = (
    "I can only help with your vehicle and driving. Try describing a car problem, for example "
    "\"my battery warning light is flashing\", \"is it safe to drive in heavy rain?\" or "
    "\"find a service centre near Pune\"."
)

SUGGESTIONS = ["My engine is overheating", "Brake warning light is on", "Is it safe to drive in heavy rain?"]


def is_vehicle_question(query):
    q = f" {query.lower()} "
    return any(h in q for h in VEHICLE_HINTS)


def classify(query):
    """Returns (intent, reply). reply is None for vehicle questions, which go to the agents."""
    q = query.strip()
    if GREETING.match(q):
        return "greeting", GREETING_REPLY
    if BYE.match(q):
        return "bye", BYE_REPLY
    if THANKS.match(q) and not is_vehicle_question(q):
        return "thanks", THANKS_REPLY
    if HELP.search(q):
        return "help", HELP_REPLY
    if is_vehicle_question(q):
        return "vehicle", None
    try:
        from manual_agent import manual_match_score
        if manual_match_score(q) >= MANUAL_SCORE_THRESHOLD:
            return "vehicle", None
    except Exception as e:  # never let the check itself break a reply
        print("Intent check: manual score failed:", e)
        return "vehicle", None
    return "off_topic", OFF_TOPIC_REPLY
