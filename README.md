# FPL Team Evaluator

Predicts points for your own team and compares them with actual points once the gameweek is over. List your players in team.txt.

This tool is meant to aid your decisions, not replace human intuition, which isn't easily
replaceable. Use its numbers as one input and make the final call yourself.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python3 evaluate_team.py     # or: python3 evaluate_team.py 16 team.txt
```

With no gameweek given, the next one is used.

## Tests

```bash
pip install -r requirements-dev.txt
python3 -m pytest
```

The tests use synthetic data and need no network access.

## Model

predicted = form x minutes share x fixture factor x chance of playing

Form and minutes come from the previous five gameweeks. The fixture factor uses the
official difficulty rating, with a hand-picked weight of 0.15 per step.

## Limitations

- A ranking aid, not an accurate points forecast.
- Past gameweeks use your current team list and current player data.
- Data comes from the public but undocumented FPL API.
