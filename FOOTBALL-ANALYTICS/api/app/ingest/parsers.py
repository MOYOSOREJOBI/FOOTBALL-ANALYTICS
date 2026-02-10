import hashlib
import json
from typing import Any


POSITION_MAP = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}


def compute_schema_hash(data: dict) -> str:
    """Compute a deterministic hash of the data schema for versioning."""
    keys = sorted(data.keys()) if isinstance(data, dict) else []
    schema_repr = json.dumps(keys, sort_keys=True)
    return hashlib.sha256(schema_repr.encode()).hexdigest()[:16]


def parse_teams(bootstrap_data: dict) -> list[dict]:
    """Extract team records from bootstrap data."""
    teams = []
    for t in bootstrap_data.get("teams", []):
        teams.append({
            "team_id": t["id"],
            "name": t["name"],
            "short_name": t.get("short_name", ""),
            "strength_overall_home": t.get("strength_overall_home"),
            "strength_overall_away": t.get("strength_overall_away"),
            "strength_attack_home": t.get("strength_attack_home"),
            "strength_attack_away": t.get("strength_attack_away"),
            "strength_defence_home": t.get("strength_defence_home"),
            "strength_defence_away": t.get("strength_defence_away"),
            "raw_json": t,
        })
    return teams


def parse_players(bootstrap_data: dict) -> list[dict]:
    """Extract player records from bootstrap data."""
    players = []
    for p in bootstrap_data.get("elements", []):
        players.append({
            "player_id": p["id"],
            "team_id": p["team"],
            "position": POSITION_MAP.get(p.get("element_type", 0), "UNK"),
            "first_name": p.get("first_name", ""),
            "second_name": p.get("second_name", ""),
            "web_name": p.get("web_name", ""),
            "price": p.get("now_cost", 0) / 10.0,
            "ownership": float(p.get("selected_by_percent", 0)),
            "form": float(p.get("form", 0)),
            "total_points": p.get("total_points", 0),
            "minutes": p.get("minutes", 0),
            "goals_scored": p.get("goals_scored", 0),
            "assists": p.get("assists", 0),
            "clean_sheets": p.get("clean_sheets", 0),
            "status": p.get("status", "a"),
            "chance_of_playing_next_round": p.get("chance_of_playing_next_round"),
            "raw_json": p,
        })
    return players


def parse_fixtures(fixtures_data: list) -> list[dict]:
    """Extract fixture records from fixtures endpoint."""
    fixtures = []
    for f in fixtures_data:
        fixtures.append({
            "fixture_id": f["id"],
            "gameweek": f.get("event"),
            "kickoff_time": f.get("kickoff_time"),
            "team_h": f["team_h"],
            "team_a": f["team_a"],
            "team_h_score": f.get("team_h_score"),
            "team_a_score": f.get("team_a_score"),
            "finished": f.get("finished", False),
            "difficulty_h": f.get("team_h_difficulty"),
            "difficulty_a": f.get("team_a_difficulty"),
            "raw_json": f,
        })
    return fixtures


def parse_player_history(player_id: int, detail_data: dict) -> list[dict]:
    """Extract gameweek history from player detail endpoint."""
    history = []
    for h in detail_data.get("history", []):
        history.append({
            "player_id": player_id,
            "gw": h.get("round", 0),
            "minutes": h.get("minutes", 0),
            "points": h.get("total_points", 0),
            "goals_scored": h.get("goals_scored", 0),
            "assists": h.get("assists", 0),
            "clean_sheets": h.get("clean_sheets", 0),
            "goals_conceded": h.get("goals_conceded", 0),
            "bonus": h.get("bonus", 0),
            "influence": float(h.get("influence", 0)),
            "creativity": float(h.get("creativity", 0)),
            "threat": float(h.get("threat", 0)),
            "ict_index": float(h.get("ict_index", 0)),
            "value": h.get("value", 0) / 10.0 if h.get("value") else None,
            "selected": h.get("selected", 0),
            "stats_json": h,
        })
    return history


def get_current_gameweek(bootstrap_data: dict) -> int:
    """Determine the current gameweek from events data."""
    events = bootstrap_data.get("events", [])
    for event in events:
        if event.get("is_current", False):
            return event["id"]
    # Fallback: find the next upcoming event
    for event in events:
        if event.get("is_next", False):
            return event["id"]
    return 1
