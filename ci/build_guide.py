"""Build the installable Forever guide from the same route the planner reads."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

NAME = "WAtlasLaymer5260"
GROUP = "WAtlas Laymer 52–60"
ROUTE = Path("dist/data/laymer-52-60.json")
ARCHIVE = Path(f"dist/assets/{NAME}.zip")


def quest_lines(action, route):
    verb, quest_id, *objective = action
    quest = route["quests"][str(quest_id)]
    if verb == "accept":
        yield f".isQuestAvailable {quest_id}"
        yield f".isNotOnQuest {quest_id}"
        for other in quest.get("exclusive", []):
            yield f".isNotOnQuest {other}"
            yield f".isQuestAvailable {other}"
        if "leadsTo" in quest:
            yield f".isNotOnQuest {quest['leadsTo']}"
            yield f".isQuestAvailable {quest['leadsTo']}"
        for prerequisite in quest.get("all", []):
            yield f".isQuestTurnedIn {prerequisite}"
        if quest.get("any"):
            yield ".isQuestTurnedIn " + ",".join(map(str, quest["any"]))
    else:
        yield f".isOnQuest {quest_id}"
        if verb == "turnin":
            yield f".isQuestComplete {quest_id}"
    target = ",".join(map(str, [quest_id, *objective]))
    yield f".{verb} {target} >> {quest['name']}"


def payload(route):
    names = {chapter["id"]: chapter["name"] for chapter in route["chapters"]}
    party_ids = {c["party"] for c in route["chapters"] if "party" in c}
    guides = []
    for chapter in route["chapters"]:
        lines = ["#forever", "<< Alliance Warrior", "#version 1",
                 f"#group {GROUP}", f"#name {chapter['name']}"]
        for step in chapter["steps"]:
            lines.extend(["step", f"    #label {step['id']}",
                          "    .xp 60,1,finished",
                          f"    >>[{step['id']}] {step['text']}"])
            if chapter["id"] in party_ids:
                rejoin = names[chapter["next"]]
                lines.append(f"    .clicknext {GROUP}\\{rejoin} >> Leave party route for {rejoin}")
            if "onlyIn" in step:
                lines.append(f"    .zoneskip {step['onlyIn']},1")
            if "skipAfter" in step:
                lines.append(f"    .isQuestAvailable {step['skipAfter']}")
            if "at" in step:
                zone, x, y = route["places"][step["at"]]
                lines.append(f"    .goto {zone},{x},{y}")
            action = step.get("action")
            if not action:
                lines.append("    +Mark this checkpoint when finished or already staged.")
            elif action[0] == "xp":
                lines.append(f"    .xp {action[1]}")
            elif action:
                lines.extend("    " + tag for tag in quest_lines(action, route))
        if "next" in chapter:
            lines.extend(["step", "    .xp 60,1,finished"])
            for target in [chapter["next"], chapter.get("party")]:
                if target:
                    name = names[target]
                    lines.append(f"    .clicknext {GROUP}\\{name} >> Continue to {name}")
        lines.extend(["step", "    #label finished", "    .xp 60 >> Stop at level 60."])
        guides.append("RXPGuides.RegisterGuide([[\n" + "\n".join(lines) + "\n]])")
    return "\n\n".join(guides) + "\n"


def build():
    guide = payload(json.loads(ROUTE.read_text())).encode()
    source = Path("addon", NAME)
    files = [(p.name, p.read_bytes()) for p in sorted(source.iterdir())]
    with ZipFile(ARCHIVE, "w") as archive:
        for name, content in [*files, ("Guides.lua", guide)]:
            entry = ZipInfo(f"{NAME}/{name}")
            archive.writestr(entry, content, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    build()
