from clipper import hooks as h


def test_broken_and_title_copy_dropped():
    T = h.hook_templates()
    bad = [("xQc thought changing the score to one", []),
           ("Speed had no idea elder guardian intro", ["Speed: Elder guardian intro"]),
           ("Speed got caught doing mandy naked GTA6", ["Speed: Mandy naked gta6"])]
    good = [("Speed did not see Merino goal coming", ["Speed: 1-0 Merino goal Full-time whistle"]),
            ("Speed had no idea Peter and Lois were waiting", ["Speed meets Peter and Lois in New York"]),
            ("Speed thought he was safe on his own boat", [])]
    for text, titles in bad:
        assert h.broken_hook(text, h.follows_template(text, T), titles)
    for text, titles in good:
        assert h.broken_hook(text, h.follows_template(text, T), titles) is None


def test_template_used_at_most_twice_per_run(monkeypatch):
    h._TEMPLATE_USES.clear()
    def fake_options(m, use_llm=True):
        return [{"text": f"{m['who']} had no idea the boat was sinking", "type": "statement", "source": "ai", "score": 12},
                {"text": f"{m['who']} on a boat", "type": "label", "source": "template", "score": 8}]
    monkeypatch.setattr(h, "options", fake_options)
    picks = [h.choose({"who": w}, i, {"hook_explore_every": 0})[0] for i, w in enumerate(["A", "B", "C"], 1)]
    assert picks[:2] == ["A had no idea the boat was sinking", "B had no idea the boat was sinking"]
    assert picks[2] == "C on a boat"
    h._TEMPLATE_USES.clear()
