STEP_MESSAGES = {
    0: (
        "👋 Hi! I'm EatSync — your personal nutrition buddy for busy days.\n\n"
        "I'll help you eat right without the stress. Takes just 2 minutes to set up!\n\n"
        "What should I call you?"
    ),
    1: (
        "Nice to meet you, {name}! 😊\n\n"
        "Quick questions — how old are you, and which city are you in?\n\n"
        "_(e.g., '28, Bangalore')_"
    ),
    2: (
        "To calculate your nutrition goals, I need your height and weight.\n\n"
        "_(e.g., '170cm, 72kg')_"
    ),
    3: "What's your diet type?",           # Buttons
    4: "What are your health goals?",       # List
    5: (
        "When do you usually wake up and start/end work?\n\n"
        "_(e.g., 'Wake 7am, work 9am to 7pm, sleep 11pm')_"
    ),
    6: (
        "Any food allergies or foods you really dislike? 🙅\n\n"
        "_(Type 'none' if nothing comes to mind)_"
    ),
    7: "Here's your profile — does this look right?",  # Confirm with buttons
}

DIET_BUTTONS = [
    {"id": "veg", "title": "🌱 Vegetarian"},
    {"id": "non_veg", "title": "🍗 Non-Veg"},
    {"id": "vegan", "title": "🌿 Vegan"},
]

DIET_BUTTONS_2 = [
    {"id": "jain", "title": "🙏 Jain"},
    {"id": "eggetarian", "title": "🥚 Eggetarian"},
]

HEALTH_GOALS_LIST = {
    "title": "Choose Your Goals",
    "button": "Select Goal",
    "sections": [
        {
            "title": "Health Goals",
            "rows": [
                {
                    "id": "weight_loss",
                    "title": "🔥 Lose Weight",
                    "description": "Calorie deficit plan",
                },
                {
                    "id": "muscle_gain",
                    "title": "💪 Build Muscle",
                    "description": "High protein plan",
                },
                {
                    "id": "maintenance",
                    "title": "⚖️ Maintain Weight",
                    "description": "Balanced plan",
                },
                {
                    "id": "energy",
                    "title": "⚡ Boost Energy",
                    "description": "Optimized nutrition",
                },
            ],
        }
    ],
}

EXTRACT_BASICS_PROMPT = """Extract age and city from this message. Output JSON only.
Message: "{message}"
Output: {{"age": <number or null>, "city": "<string or null>"}}"""

EXTRACT_METRICS_PROMPT = """Extract height in cm and weight in kg. Output JSON only.
Message: "{message}"
Examples: "170cm 72kg" -> {{"height_cm": 170, "weight_kg": 72}}
"5'8 68" -> {{"height_cm": 173, "weight_kg": 68}}
Output: {{"height_cm": <number or null>, "weight_kg": <number or null>}}"""

EXTRACT_SCHEDULE_PROMPT = """Extract wake_time, work_start_time, work_end_time, sleep_time from message.
Use 24h format (HH:MM). Output JSON only.
Message: "{message}"
Output: {{"wake_time": "<HH:MM or null>", "work_start_time": "<HH:MM or null>", "work_end_time": "<HH:MM or null>", "sleep_time": "<HH:MM or null>"}}"""

EXTRACT_PREFERENCES_PROMPT = """Extract food allergies and disliked foods from message. Output JSON only.
Message: "{message}"
Output: {{"allergies": ["..."], "disliked_foods": ["..."]}}
If user says 'none' or similar, return empty lists."""
