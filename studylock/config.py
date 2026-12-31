"""Fixed content and default settings for StudyLock Pro."""

# The exact 10-line passage used for the voluntary-unlock typing challenge.
PASSAGE_LINES: list[str] = [
    "I am responsible for my own future.",
    "Every minute I waste takes me away from my goals.",
    "Every minute I study brings me closer to success.",
    "I will not allow distractions to control my decisions.",
    "My dreams are bigger than my temporary desires.",
    "I will complete every lecture I have planned today.",
    "I will solve questions instead of avoiding them.",
    "I will protect my time and respect my discipline.",
    "I will finish my tasks before rewarding myself.",
    "I will make today count and earn my success.",
]

# Domains reachable during lockdown. An entry also allows its subdomains,
# so "pw.live" covers "www.pw.live" and "videos.pw.live".
DEFAULT_ALLOWED_DOMAINS: list[str] = [
    "pw.live",
    "physicswallah.com",
    "gemini.google.com",
    "accounts.google.com",  # only needed for sign-in
]

APP_NAME = "StudyLock Pro"
