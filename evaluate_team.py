"""Predict (and, once played, check) the points for your own team.

Usage: python3 evaluate_team.py [gameweek] [team file]
"""
import sys
import unicodedata

from fpl_model import Gameweek


def plain(text):
    text = text.strip().lower().replace("ß", "ss").replace("ø", "o")
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def find(gw, entry):
    """Match "Name" or "Name (TEAM)" to exactly one player."""
    name, _, team = entry.partition("(")
    team = team.strip(" )").upper()
    pool = [i for i, p in gw.players.items() if not team or gw.teams[p["team"]] == team]
    found = [i for i in pool if plain(gw.players[i]["web_name"]) == plain(name)]
    if not found:
        found = [i for i in pool if plain(name) in plain(
            f"{gw.players[i]['first_name']} {gw.players[i]['second_name']}")]
    if len(found) != 1:
        options = ", ".join(f"{gw.players[i]['web_name']} ({gw.teams[gw.players[i]['team']]})"
                            for i in found) or "none"
        raise SystemExit(f"'{entry}' must match one player. Matches: {options}")
    return found[0]


def read_team(path):
    """Lines look like "start: Name", "captain: Name", "vice: Name" or "bench: Name"."""
    with open(path, encoding="utf-8") as handle:
        lines = [line.split(":", 1) for line in handle if ":" in line and not line.startswith("#")]
    return [(role.strip().lower(), name.strip()) for role, name in lines]


def main():
    gw = Gameweek(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    team = read_team(sys.argv[2] if len(sys.argv) > 2 else "team.txt")
    actual = gw.actual_points() if gw.finished else {}
    predicted_total = actual_total = 0

    print(f"Gameweek {gw.number}" + ("" if gw.finished else " (not finished)"))
    for role, name in team:
        i = find(gw, name)
        player = gw.players[i]
        points = gw.predict(i)
        multiplier = 0 if role == "bench" else 2 if role == "captain" else 1
        predicted_total += points * multiplier
        line = f"{role:8} {player['web_name']:18} {gw.matches(player['team'])[0]:12} {points:5.1f}"
        if gw.finished:
            actual_total += actual.get(i, 0) * multiplier
            line += f"  actual {actual.get(i, 0)}"
        print(line)

    print(f"Predicted total (captain doubled, bench left out): {predicted_total:.1f}")
    if gw.finished:
        print(f"Actual total (before auto-subs and vice-captain): {actual_total}")


if __name__ == "__main__":
    main()
