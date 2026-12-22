"""Data loading and the points model.

predicted = form x share of minutes played x fixture factor x chance of playing
Form and minutes come from the five gameweeks before the target one.
"""
import requests

API = "https://fantasy.premierleague.com/api/"
WINDOW = 5


def get(path):
    response = requests.get(API + path, timeout=30)
    response.raise_for_status()
    return response.json()


class Gameweek:
    def __init__(self, number=None):
        boot = get("bootstrap-static/")
        events = boot["events"]
        self.number = number or next((e["id"] for e in events if e["is_next"]), None)
        if self.number is None or not 1 < self.number <= len(events):
            raise SystemExit("Choose a gameweek from 2 to the end of the season.")
        self.finished = events[self.number - 1]["finished"]
        self.players = {p["id"]: p for p in boot["elements"] if p["element_type"] <= 4}
        self.teams = {t["id"]: t["short_name"] for t in boot["teams"]}
        self.fixtures = get(f"fixtures/?event={self.number}")
        self.history = [self._stats(g) for g in
                        range(max(1, self.number - WINDOW), self.number)]

    @staticmethod
    def _stats(number):
        return {e["id"]: e["stats"] for e in get(f"event/{number}/live/")["elements"]}

    def actual_points(self):
        return {i: s["total_points"] for i, s in self._stats(self.number).items()}

    def matches(self, team):
        """Return (opponents, fixture factor). Handles blank and double gameweeks."""
        opponents, factor = [], 0.0
        for f in self.fixtures:
            for side, other, venue in (("h", "a", "H"), ("a", "h", "A")):
                if f[f"team_{side}"] == team:
                    factor += 1 + 0.15 * (3 - f[f"team_{side}_difficulty"])
                    opponents.append(f"{self.teams[f[f'team_{other}']]} ({venue})")
        return ", ".join(opponents) or "no match", factor

    def predict(self, player_id):
        player = self.players[player_id]
        weeks = [w.get(player_id, {"total_points": 0, "minutes": 0}) for w in self.history]
        form = sum(w["total_points"] for w in weeks) / len(weeks)
        share = min(sum(w["minutes"] for w in weeks) / (90 * len(weeks)), 1)
        # Today's injury flag says nothing about a match already played.
        chance = player["chance_of_playing_next_round"]
        fit = 1.0 if self.finished or chance is None else chance / 100
        return form * share * fit * self.matches(player["team"])[1]
