"""Интеграционные проверки ввода, вывода и диагностики CLI."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
EXPECTED = {
    "server": {"http": {"address": "127.0.0.1", "port": 8080, "workers": 4},
               "logs": {"level": "info", "file": "logs/app.log"}},
    "game": {"title": "Лесная тропа",
             "player": {"name": "Лучник", "health": 100, "energy": 30},
             "level": {"difficulty": "normal", "lives": 3}},
    "booking": {"venue": "Зал А", "capacity": 36,
                "booking": {"policy": {"window": 7,
                                       "cancellation": "разрешена"},
                            "timezone": "Europe/Moscow"},
                "holidays": {}},
}


def invoke(source, path):
    """Запустить конвертер как отдельный процесс, передав байты в stdin."""
    return subprocess.run([sys.executable, "-m", "src", "-o", str(path)],
                          input=source, capture_output=True, check=False)


class CliTests(unittest.TestCase):
    """Запустить конвертер на файлах и оценить результат."""

    def test_examples(self):
        """Три примера порождают корректный YAML с ожидаемыми значениями."""
        with tempfile.TemporaryDirectory() as directory:
            for name, expected in EXPECTED.items():
                with self.subTest(example=name):
                    out = Path(directory) / f"{name}.yaml"
                    data = (EXAMPLES / f"{name}.conf").read_bytes()
                    result = invoke(data, out)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, b"")
                    self.assertEqual(yaml.safe_load(out.read_text()), expected)

    def test_error_preserves_output(self):
        """Синтаксическая ошибка не затирает существующий YAML."""
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "old.yaml"
            out.write_text("old: true\n", encoding="utf-8")
            result = invoke(b"table(a=>0)", out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("строка 1, столбец", result.stderr.decode("utf-8"))
            self.assertEqual(out.read_text(), "old: true\n")

    def test_string_type_preserved(self):
        """Строки, похожие на числа и булевы значения, остаются текстом."""
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "scalars.yaml"
            source = b'table(number=>@"42", flag=>@"yes", empty=>@"")'
            self.assertEqual(invoke(source, out).returncode, 0)
            self.assertEqual(yaml.safe_load(out.read_text()),
                             {"number": "42", "flag": "yes", "empty": ""})
