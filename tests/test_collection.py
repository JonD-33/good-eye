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
    """Once per install, a good photo with a real subject among a new user's first 20 is nudged just over the line to
    Diamond (or Masterpiece when it's close), shown as its own bonus line. A photo of nothing never gets it."""
    from pathlib import Path
    from goodeye import collection, session
    def cards(scores, subject=True):
        parts = [(20, "rule of thirds"), (7, "scenery")] if subject else [(20, "rule of thirds")]
        return [session.Card(Path(f"p{i}.jpg"), Path(f"p{i}_goodeye.jpg"), s - 5, s, "Ruby", 4, [], None,
                             parts=list(parts)) for i, s in enumerate(scores)]
    st = collection.Store()
    assert collection.good_eye_boost(st, cards([70, 72, 60, 65, 71, 68])) is None      # none good enough yet
    assert collection.good_eye_boost(st, cards([88], subject=False)) is None             # a wall, however it scores
    assert not st.good_eye_given
    batch = cards([74, 81, 66, 79, 70, 60])
    got = collection.good_eye_boost(st, batch)                                          # a Ruby with a subject
    assert got is batch[1] and got.after == 90 and got.tier == "Diamond"
    assert got.parts[0] == (9, collection.GOOD_EYE) and st.good_eye_given
    assert collection.GOOD_EYE == "You've got a Good Eye"
    assert collection.good_eye_boost(st, cards([88, 70])) is None                        # never again
    st.photos_seen = 0; st.good_eye_given = False
    big = cards([93] + [50] * 11)
    assert collection.good_eye_boost(st, big).after == 97 and big[0].tier == "Masterpiece"   # close: +4
    st2 = collection.Store()
    assert collection.good_eye_boost(st2, cards([60] * 20)) is None                      # 20 plain photos
    assert collection.good_eye_boost(st2, cards([88])) is None and not st2.good_eye_given    # too late now
    p = tmp_path / "g.json"; collection.save(st, p)
    back = collection.load(p)
    assert back.good_eye_given and back.photos_seen == 12


def test_milestones_and_first_reveals():
    """The first card of each gem gets one reveal, ever; milestones are earned once each."""
    from pathlib import Path
    from goodeye import collection, milestones, session
    st = collection.Store()
    def card(score, tier, parts=()):
        return session.Card(Path("p.jpg"), Path("p_goodeye.jpg"), score, score, tier, 1, [], None, parts=list(parts))
    a, b, c = card(62, "Sapphire"), card(66, "Sapphire"), card(84, "Ruby", [(10, "golden spiral")])
    st.photos_seen = 3
    first = milestones.note_graded(st, [a, b, c])
    assert first == [b, c]                                  # lowest gem first, the best card of each
    assert milestones.note_graded(st, [card(68, "Sapphire")]) == []      # never again for the same gem
    got = [t for t, _ in milestones.check(st)]
    assert "First photo graded" in got and "First golden spiral" in got and "First Ruby" in got
    assert milestones.check(st) == []                       # each one once
    st.cards = [{"tier": "Ruby", "path": f"r{i}"} for i in range(10)]
    assert [t for t, _ in milestones.check(st)] == ["10 Rubies"]
    st.cards += [{"tier": "Masterpiece", "path": f"m{i}"} for i in range(3)]
    assert "3 Masterpieces" in [t for t, _ in milestones.check(st)]
    titles = [p[0] for p in milestones.progress(st)]
    assert "50 Quartz cards" in titles and "10 Masterpieces" in titles and "30 Masterpieces" not in titles
