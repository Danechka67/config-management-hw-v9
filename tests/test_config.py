"""Проверки грамматики варианта 9."""

import unittest

from src.config import ConfigError, parse_config


class ConfigTests(unittest.TestCase):
    """Проверки синтаксиса и преобразования значений."""

    def test_scalars(self):
        """Разобрать число, строку и пустую строку как корень."""
        cases = {"123": 123, '@"текст"': "текст", '@""': ""}
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(parse_config(source), expected)

    def test_nested_tables(self):
        """Вложить значения разных типов в один словарь."""
        source = 'table(a => table(a => 1,), b => @"да", c => table())'
        self.assertEqual(parse_config(source),
                         {"a": {"a": 1}, "b": "да", "c": {}})

    def test_comments(self):
        """Игнорировать оба вида комментариев вне строки."""
        source = """// строка
        table(<!-- две
        строки --> value => @"// и <!-- это текст -->", // хвост
        next => 7)
        """
        self.assertEqual(parse_config(source),
                         {"value": "// и <!-- это текст -->", "next": 7})

    def test_syntax_errors(self):
        """Отклонить числа, идентификаторы и конструкции вне грамматики."""
        for source in ("0", "01", "-1", '1.2', "table(A => 1)",
                       "table(a2 => 1)", "table(a = 1)", "table(a => 1",
                       '@"незакрытая', "1 <!-- незакрытый", "1 2", ""):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, r"строка \d+, столбец"):
                    parse_config(source)

    def test_duplicate_key(self):
        """Показать позицию повторного ключа в таблице."""
        with self.assertRaisesRegex(ConfigError, "строка 2.*повтор ключа"):
            parse_config("table(a => 1,\na => 2)")
