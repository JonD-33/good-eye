from PIL import Image
from goodeye import session
from test_engine import scene


def test_run_makes_copies_and_cards(tmp_path):
    paths = []
    for i, kw in enumerate([dict(sx=.62, sy=.3, tilt=3), dict(sx=.3, sy=.3), dict(sx=.3, sy=.3, blur=4)]):
        p = tmp_path / f"p{i}.jpg"; scene(**kw).save(p, quality=95); paths.append(p)
    seen = []
    cards = session.run(paths, progress=lambda i, n, c: seen.append(i))
    assert seen == [1, 2, 3]
    assert all(p.exists() for p in paths)                      # originals still there
    done = [c for c in cards if c.skipped is None]
    assert done and all(c.output.exists() for c in done)
    assert not any(c.skipped for c in cards)                   # near-same shots are kept and scored
    burst = [c for c in cards if c.burst_size == 2]
    assert len(burst) == 2 and sum(c.best_of_burst for c in burst) == 1
    assert next(c for c in burst if c.best_of_burst).source.name == "p1.jpg"   # the sharp one wins
    s = session.summary(cards)
    assert s["polished"] == len(done) and sum(s["tiers"].values()) == len(done)
