from __future__ import annotations

import io

import pytest

from jobradar import main


def test_utf8_stdout_lets_the_digest_print_on_a_cp1252_console(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw = io.BytesIO()
    console = io.TextIOWrapper(raw, encoding="cp1252")  # Windows default when redirected
    monkeypatch.setattr("sys.stdout", console)

    main.use_utf8_stdout()
    print("🎯 <b>JobRadar</b> · 28 Nov")
    console.flush()

    assert raw.getvalue().decode("utf-8").startswith("🎯 <b>JobRadar</b> · 28 Nov")


def test_backfill_days_rejected_with_fetch_only() -> None:
    with pytest.raises(SystemExit):
        main.main(["--fetch-only", "--backfill-days", "7"])
