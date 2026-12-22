"""Tests for the points model. All data here is synthetic: no real players."""
import pytest

import fpl_model

PLAYER = 1
TEAM, RIVAL, OTHER = 1, 2, 3


def fixture(home, away, home_difficulty=3, away_difficulty=3):
    return {"team_h": home, "team_a": away,
            "team_h_difficulty": home_difficulty,
            "team_a_difficulty": away_difficulty}


@pytest.fixture
def make_gameweek(monkeypatch):
    """Build a Gameweek from a fake API; weeks: {number: (points, minutes)}."""
    def build(weeks, fixtures, chance=None, finished=False, number=7):
        boot = {
            "events": [{"id": n, "is_next": n == number, "finished": finished}
                       for n in range(1, 39)],
            "elements": [{"id": PLAYER, "element_type": 3, "team": TEAM,
                          "chance_of_playing_next_round": chance}],
            "teams": [{"id": TEAM, "short_name": "AAA"},
                      {"id": RIVAL, "short_name": "BBB"},
                      {"id": OTHER, "short_name": "CCC"}],
        }

        def fake_get(path):
            if path == "bootstrap-static/":
                return boot
            if path == f"fixtures/?event={number}":
                return fixtures
            week = int(path.split("/")[1])
            if week not in weeks:
                return {"elements": []}
            points, minutes = weeks[week]
            return {"elements": [{"id": PLAYER, "stats": {
                "total_points": points, "minutes": minutes}}]}

        monkeypatch.setattr(fpl_model, "get", fake_get)
        return fpl_model.Gameweek()

    return build


def every_week(points, minutes):
    return {week: (points, minutes) for week in range(2, 7)}


def test_all_four_factors_are_multiplied(make_gameweek):
    weeks = {2: (2, 90), 3: (4, 90), 4: (6, 45), 5: (8, 90), 6: (10, 45)}
    gw = make_gameweek(weeks, [fixture(TEAM, RIVAL, home_difficulty=2)],
                       chance=75)
    # form 6 x minutes 0.8 x fixture 1.15 x chance 0.75
    assert gw.predict(PLAYER) == pytest.approx(4.14)


@pytest.mark.parametrize("difficulty, factor", [
    (1, 1.30), (2, 1.15), (3, 1.00), (4, 0.85), (5, 0.70)])
def test_fixture_factor(make_gameweek, difficulty, factor):
    gw = make_gameweek(every_week(10, 90),
                       [fixture(TEAM, RIVAL, home_difficulty=difficulty)])
    assert gw.predict(PLAYER) == pytest.approx(10 * factor)


def test_away_player_uses_away_difficulty(make_gameweek):
    gw = make_gameweek(every_week(10, 90),
                       [fixture(RIVAL, TEAM, 5, away_difficulty=2)])
    assert gw.matches(TEAM)[0] == "BBB (A)"
    assert gw.predict(PLAYER) == pytest.approx(11.5)


def test_blank_gameweek_scores_zero(make_gameweek):
    gw = make_gameweek(every_week(10, 90), [fixture(RIVAL, OTHER)])
    assert gw.predict(PLAYER) == 0


def test_double_gameweek_adds_both_fixtures(make_gameweek):
    gw = make_gameweek(every_week(10, 90),
                       [fixture(TEAM, RIVAL), fixture(OTHER, TEAM, 3, 4)])
    assert gw.predict(PLAYER) == pytest.approx(18.5)


@pytest.mark.parametrize("chance, expected", [(None, 10), (50, 5), (0, 0)])
def test_chance_of_playing(make_gameweek, chance, expected):
    gw = make_gameweek(every_week(10, 90), [fixture(TEAM, RIVAL)], chance)
    assert gw.predict(PLAYER) == pytest.approx(expected)


def test_finished_gameweek_ignores_current_injury_flag(make_gameweek):
    gw = make_gameweek(every_week(10, 90), [fixture(TEAM, RIVAL)],
                       chance=0, finished=True)
    assert gw.predict(PLAYER) == pytest.approx(10)


def test_weeks_without_a_record_count_as_zero(make_gameweek):
    gw = make_gameweek({6: (10, 90)}, [fixture(TEAM, RIVAL)])
    # form 2 x minutes 0.2
    assert gw.predict(PLAYER) == pytest.approx(0.4)


def test_only_previous_five_gameweeks_count(make_gameweek):
    weeks = {**every_week(10, 90), 1: (100, 90), 7: (100, 90)}
    gw = make_gameweek(weeks, [fixture(TEAM, RIVAL)])
    assert gw.predict(PLAYER) == pytest.approx(10)


def test_minutes_share_is_capped_at_one(make_gameweek):
    gw = make_gameweek(every_week(10, 180), [fixture(TEAM, RIVAL)])
    assert gw.predict(PLAYER) == pytest.approx(10)
