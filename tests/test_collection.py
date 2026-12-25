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


def test_good_eye_boost_once(tmp_path):
    """Once per install, the best of a new user's first 10 to 20 photos is lifted to Diamond or
    Masterpiece, shown as its own bonus line so the parts still add up."""
    from pathlib import Path
    from goodeye import collection, session
    def cards(scores):
        return [session.Card(Path(f"p{i}.jpg"), Path(f"p{i}_goodeye.jpg"), s - 5, s, "Ruby", 4, [], None,
                             parts=[(20, "rule of thirds"), (4, "layers of depth")]) for i, s in enumerate(scores)]
    st = collection.Store()
    assert collection.good_eye_boost(st, cards([70, 72, 60, 65, 71, 68])) is None      # 6 photos: too soon
    batch = cards([74, 81, 66, 79, 70, 60])
    got = collection.good_eye_boost(st, batch)                                          # 12 photos: now
    assert got is batch[1] and got.after == 90 and got.tier == "Diamond"
    assert got.parts[0] == (9, collection.GOOD_EYE) and st.good_eye_given
    assert collection.GOOD_EYE == "You've got a Good Eye"
    assert collection.good_eye_boost(st, cards([88, 70])) is None                        # never again
    st.photos_seen = 0; st.good_eye_given = False
    big = cards([86] + [50] * 11)
    assert collection.good_eye_boost(st, big).after == 97 and big[0].tier == "Masterpiece"
    p = tmp_path / "g.json"; collection.save(st, p)
    back = collection.load(p)
    assert back.good_eye_given and back.photos_seen == 12
