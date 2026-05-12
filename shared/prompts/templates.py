"""
Jinja2-style template strings used to build LLM prompt context.
Rendered via Python .format() or Jinja2 Environment as needed.
"""

from jinja2 import Environment, StrictUndefined

_env = Environment(undefined=StrictUndefined, autoescape=False)


# ---------------------------------------------------------------------------
# User profile context — compact single-line for injection into any prompt
# ---------------------------------------------------------------------------
USER_PROFILE_CONTEXT_TEMPLATE = (
    "Name:{{ name }}"
    "|Age:{{ age }}"
    "|City:{{ city }}"
    "|Diet:{{ diet_type }}"
    "|Goals:{{ goals }}"
    "|Cal:{{ calories }}kcal"
    "|Protein:{{ protein }}g"
    "|Wake:{{ wake }}"
    "|Work:{{ work_start }}-{{ work_end }}"
    "|Sleep:{{ sleep }}"
    "|Streak:{{ streak }}d"
    "|Adherence:{{ adherence }}%"
)

_user_profile_tmpl = _env.from_string(USER_PROFILE_CONTEXT_TEMPLATE)


def render_user_profile_context(
    name: str,
    age: int | None,
    city: str | None,
    diet_type: str,
    goals: list[str],
    calories: int,
    protein: float,
    wake: str,
    work_start: str,
    work_end: str,
    sleep: str,
    streak: int,
    adherence: float,
) -> str:
    return _user_profile_tmpl.render(
        name=name or "User",
        age=age or "?",
        city=city or "?",
        diet_type=diet_type,
        goals=",".join(goals) if goals else "general health",
        calories=calories,
        protein=protein,
        wake=wake or "?",
        work_start=work_start or "?",
        work_end=work_end or "?",
        sleep=sleep or "?",
        streak=streak,
        adherence=round(adherence, 1),
    )


# ---------------------------------------------------------------------------
# Meal log extraction prompt
# ---------------------------------------------------------------------------
MEAL_LOG_PROMPT_TEMPLATE = (
    "Log meal from: {{ user_message }}\n"
    "Diet: {{ diet_type }}\n"
    "Known foods context: {{ food_context }}\n"
    "Output JSON array only, no explanation:\n"
    '[{"name": str, "quantity_g": float, "calories": float, '
    '"protein_g": float, "carbs_g": float, "fat_g": float}]'
)

_meal_log_tmpl = _env.from_string(MEAL_LOG_PROMPT_TEMPLATE)


def render_meal_log_prompt(
    user_message: str,
    diet_type: str,
    food_context: str = "",
) -> str:
    return _meal_log_tmpl.render(
        user_message=user_message,
        diet_type=diet_type,
        food_context=food_context or "standard Indian nutrition database",
    )


# ---------------------------------------------------------------------------
# Accountability nudge prompt
# ---------------------------------------------------------------------------
NUDGE_PROMPT_TEMPLATE = (
    "Name:{{ name }} Adherence:{{ score }}% Missed:{{ missed }} Streak:{{ streak }}d.\n"
    "Write ONE WhatsApp nudge message. Empathetic, no shame, max 2 sentences."
)

_nudge_tmpl = _env.from_string(NUDGE_PROMPT_TEMPLATE)


def render_nudge_prompt(
    name: str,
    score: float,
    missed: int,
    streak: int,
) -> str:
    return _nudge_tmpl.render(
        name=name or "there",
        score=round(score, 1),
        missed=missed,
        streak=streak,
    )


# ---------------------------------------------------------------------------
# Grocery cart WhatsApp display template
# ---------------------------------------------------------------------------
GROCERY_CART_TEMPLATE = (
    "🛒 *Your Weekly Grocery Cart*\n"
    "Week of {{ week_start }}\n\n"
    "{% for section_name, section_items in sections.items() %}"
    "*{{ section_name | title }}*\n"
    "{% for item in section_items %}"
    "• {{ item.name }} ({{ item.qty_description }}) — ₹{{ item.price_inr | int }}\n"
    "{% endfor %}\n"
    "{% endfor %}"
    "─────────────────\n"
    "*Total: ₹{{ total_cost | int }}* ({{ total_items }} items)\n\n"
    "Reply *YES* to approve or *EDIT* to make changes."
)

_grocery_cart_tmpl = _env.from_string(GROCERY_CART_TEMPLATE)


def render_grocery_cart(
    week_start: str,
    items: list[dict],
    total_cost: float,
) -> str:
    """
    Render a WhatsApp-friendly grocery cart message.
    items: list of CartItem dicts with keys: name, qty_description, price_inr, category
    """
    sections: dict[str, list[dict]] = {}
    for item in items:
        cat = item.get("category", "other").capitalize()
        sections.setdefault(cat, []).append(item)

    return _grocery_cart_tmpl.render(
        week_start=week_start,
        sections=sections,
        total_cost=total_cost,
        total_items=len(items),
    )
