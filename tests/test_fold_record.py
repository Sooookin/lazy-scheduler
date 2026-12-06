# -*- coding: utf-8 -*-
"""접어 둔 창의 기록 (window.json). 띠 폭이 바뀐 판(2026-12-06 80 → 56)에서 예전 기록으로 켜도
창이 새 띠 폭만큼 좁게 떠야 한다 - 예전 값 그대로면 판이 창 오른쪽에 잘린다."""
import json
import re

from desktop import ui


def _load(tmp_path, monkeypatch, rec):
    f = tmp_path / "window.json"
    f.write_text(json.dumps(rec), encoding="utf-8")
    monkeypatch.setattr(ui, "_FOLD_FILE", str(f))
    return ui._fold_load()


def test_old_record_is_rescaled_to_the_new_strip(tmp_path, monkeypatch):
    assert _load(tmp_path, monkeypatch, {"fold": 147}) == round(147 * ui.FOLD_CSS / 160)


def test_current_record_is_kept(tmp_path, monkeypatch):
    assert _load(tmp_path, monkeypatch, {"fold": 169, "css": ui.FOLD_CSS}) == 169


def test_save_writes_the_strip_width(tmp_path, monkeypatch):
    f = tmp_path / "window.json"
    monkeypatch.setattr(ui, "_FOLD_FILE", str(f))
    monkeypatch.setattr(ui, "_fold", [169])
    ui._fold_save()
    assert json.loads(f.read_text(encoding="utf-8")) == {"fold": 169, "css": ui.FOLD_CSS}


def test_page_and_window_agree_on_the_strip():
    """app.js 의 FOLD_CSS · style.css 의 접은 띠 폭이 ui.FOLD_CSS 와 맞는다."""
    js = open(ui.os.path.join(ui.paths.WEB_DIR, "app.js"), encoding="utf-8").read()
    css = open(ui.os.path.join(ui.paths.WEB_DIR, "style.css"), encoding="utf-8").read()
    assert int(re.search(r"var FOLD_CSS = (\d+)", js).group(1)) == ui.FOLD_CSS
    assert 240 - int(re.search(r"body\.folded\{--sidew:(\d+)px\}", css).group(1)) == ui.FOLD_CSS
