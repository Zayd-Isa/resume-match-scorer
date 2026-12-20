from __future__ import annotations

from .skills import Skill

# fill-in templates per skill category, the [brackets] are for your own details
TEMPLATES = {
    "language": "Built [project or feature] in {skill}, [result, e.g. cut processing time by X%]",
    "ml": "Used {skill} to [solve problem], improving [metric] from [before] to [after]",
    "ml_tool": "Trained and evaluated [model] with {skill}, reaching [metric] on [dataset]",
    "data": "Analysed [dataset] with {skill} and found [insight] that led to [decision]",
    "database": "Designed a {skill} schema for [app], supporting [scale or feature]",
    "cloud": "Deployed [service] with {skill}, [result, e.g. deploy time from X to Y]",
    "web": "Built [feature or API] with {skill}, used by [number] users",
    "mobile": "Shipped [app or feature] for {skill}, reaching [downloads, rating or users]",
    "practice": "Introduced {skill} on [project], [result]",
    "soft": "[Situation] where you showed {skill}, and what came out of it",
}

MAX_SUGGESTIONS = 6


def suggest_bullets(missing_required: list[Skill], missing_preferred: list[Skill]) -> list[tuple[Skill, str]]:
    out = []
    for skill in [*missing_required, *missing_preferred][:MAX_SUGGESTIONS]:
        template = TEMPLATES.get(skill.category, TEMPLATES["practice"])
        out.append((skill, template.format(skill=skill.name)))
    return out
