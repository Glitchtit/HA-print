import json

from app.options import Options


def _load(tmp_path, data):
    path = tmp_path / "options.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return Options.load(path=str(path))


def test_print_density_zero_is_kept(tmp_path):
    assert _load(tmp_path, {"printer_host": "p", "print_density": 0}).print_density == 0


def test_print_density_missing_defaults_to_5(tmp_path):
    assert _load(tmp_path, {"printer_host": "p"}).print_density == 5
