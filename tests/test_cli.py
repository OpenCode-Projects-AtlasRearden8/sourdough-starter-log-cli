from sourdough_log import cli


def _base(path):
    return ["--data", str(path)]


def test_feed_then_list(tmp_path, capsys):
    log = tmp_path / "log.json"
    assert cli.main(_base(log) + ["feed", "--ratio", "1:5:5", "--temp", "68", "--rise-hours", "9"]) == 0
    assert log.exists()
    capsys.readouterr()
    assert cli.main(_base(log) + ["list"]) == 0
    out = capsys.readouterr().out
    assert "feed-0001" in out
    assert "1:5:5" in out


def test_bake_then_suggest(tmp_path, capsys):
    log = tmp_path / "log.json"
    cli.main(_base(log) + ["bake", "--score", "9", "--bulk-hours", "5.5", "--temp", "74"])
    cli.main(_base(log) + ["bake", "--score", "5", "--bulk-hours", "3", "--temp", "66"])
    capsys.readouterr()
    assert cli.main(_base(log) + ["suggest"]) == 0
    out = capsys.readouterr().out
    assert "Timing suggestions from your log" in out
    assert "bulk fermented longer" in out


def test_export_markdown(tmp_path, capsys):
    log = tmp_path / "log.json"
    cli.main(_base(log) + ["feed"])
    target = tmp_path / "export" / "log.md"
    assert cli.main(_base(log) + ["export", "--format", "markdown", "--out", str(target)]) == 0
    assert target.exists()
    assert "Sourdough Starter Log" in target.read_text(encoding="utf-8")
    assert "Wrote Markdown export" in capsys.readouterr().out


def test_export_csv(tmp_path, capsys):
    log = tmp_path / "log.json"
    cli.main(_base(log) + ["bake", "--score", "8"])
    target = tmp_path / "csv"
    assert cli.main(_base(log) + ["export", "--format", "csv", "--out", str(target)]) == 0
    assert (target / "bakes.csv").exists()
    assert (target / "feedings.csv").exists()


def test_invalid_ratio_returns_two(tmp_path, capsys):
    log = tmp_path / "log.json"
    code = cli.main(_base(log) + ["feed", "--ratio", "nope"])
    assert code == 2
    assert "Error:" in capsys.readouterr().err


def test_invalid_score_returns_two(tmp_path, capsys):
    log = tmp_path / "log.json"
    code = cli.main(_base(log) + ["bake", "--score", "99"])
    assert code == 2
    assert "--score" in capsys.readouterr().err


def test_summarize_failure_returns_one(tmp_path, capsys, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("no endpoint")

    monkeypatch.setattr(cli, "summarize", boom)
    log = tmp_path / "log.json"
    code = cli.main(_base(log) + ["summarize"])
    assert code == 1
    assert "Summary unavailable" in capsys.readouterr().err


def test_summarize_success_prints_text(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "summarize", lambda *a, **k: "Extend bulk by 30 minutes.")
    log = tmp_path / "log.json"
    code = cli.main(_base(log) + ["summarize"])
    assert code == 0
    assert "Extend bulk by 30 minutes." in capsys.readouterr().out


def test_missing_subcommand_exits_with_two():
    try:
        cli.main([])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("expected SystemExit")
