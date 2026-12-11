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

    def test_constants(self):
        """Подставить число, строку и словарь, в том числе во вложении."""
        source = """
        var count := 12
        var route := @"каталог"
        var defaults := table(max => |count|, name => |route|)
        var alias := |defaults|
        table(service => table(settings => |alias|), limit => |count|)
        """
        self.assertEqual(parse_config(source), {
            "service": {"settings": {"max": 12, "name": "каталог"}},
            "limit": 12,
        })
        self.assertEqual(parse_config("var n := 8 |n|"), 8)

    def test_undefined_constants(self):
        """Ссылки вперёд и ссылки между документами запрещены."""
        self.assertEqual(parse_config("var n := 1 |n|"), 1)
        for source in ("|n|", "var a := |b| var b := 2 |a|",
                       "var a := |a| |a|", "table(a => |unknown|)"):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "не объявлена"):
                    parse_config(source)

    def test_redeclared_constant(self):
        """Повторное объявление отклоняется с номером строки."""
        with self.assertRaisesRegex(ConfigError, "строка 2.*уже объявлена"):
            parse_config("var a := 1\nvar a := 2\n|a|")
