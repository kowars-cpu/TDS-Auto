# TDS Auto Player v0.3.0

Windows desktop planner for Tower Defense Simulator strategies.

## Features
- Strategy Builder: plan actions by wave.
- Loadout Manager: save six-tower loadouts.
- Map Database: built-in local entries, ready for JSON-based online updates.
- Strategy Tester: simplified offline validation/simulation.
- Statistics: local test counters.
- Notifications: event history page (notification events are being expanded).

## Build
GitHub Actions builds a standalone Windows EXE. Open Actions → Build TDS Auto Player → latest run → Artifacts.

## Local development
Python 3.12 recommended:
`pip install -r requirements.txt`
`python main.py`

## Important
The simulator is an approximate planning tool, not a live game controller and not an authoritative reproduction of current TDS balance. Map entries are sample placeholders and should be verified before use.
