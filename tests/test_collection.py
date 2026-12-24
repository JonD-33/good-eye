from pathlib import Path
from goodeye import collection
from goodeye.session import Card


def mk(tier, i): return Card(Path(f"s{i}.jpg"), Path(f"o{i}.jpg"), 50, 80, tier, 1, [], None)


def test_unlock_and_secret(tmp_path):
    f = tmp_path / "c.json"
    s = collection.load(f)
    assert s.settings.shooting_tips is True and s.settings.card_reveal and s.settings.rarities
    r = collection.add_cards(s, [mk("Ruby", i) for i in range(5)])
    assert "Aurora card frame" in r["unlocked"] and not r["first_masterpiece"]
    r = collection.add_cards(s, [mk("Masterpiece", 9)])
    assert r["first_masterpiece"]
    assert not collection.add_cards(s, [mk("Masterpiece", 10)])["first_masterpiece"]
    collection.save(s, f)
    s2 = collection.load(f)
    assert collection.counts(s2)["Ruby"] == 5 and s2.seen_secret
    name, tier, need, have = collection.next_unlock(s2)
    assert have <= need


def test_old_settings_turn_tips_on(tmp_path):
    """Tips used to start off; a phone that saved that old default gets them on, once."""
    import json
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"cards": [], "unlocked": [], "settings": {"shooting_tips": False}}))
    s = collection.load(f)
    assert s.settings.shooting_tips is True and s.settings.version == 2
    s.settings.shooting_tips = False; collection.save(s, f)
    assert collection.load(f).settings.shooting_tips is False      # turning them off sticks
