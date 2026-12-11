"""Разбор учебного языка по грамматике Lark."""

from pathlib import Path

from lark import Lark, Transformer_NonRecursive, UnexpectedInput, v_args
from lark.exceptions import VisitError

GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark(GRAMMAR.read_text(encoding="utf-8"), parser="lalr",
              propagate_positions=True, maybe_placeholders=False)
END_TOKEN = "$END"


class ConfigError(ValueError):
    """Ошибка конфигурации с позицией в исходном тексте."""


def diagnostic(meta, message):
    """Добавить координаты правила к диагностике."""
    return ConfigError(f"строка {meta.line}, столбец {meta.column}: {message}")


def syntax_error(source, error):
    """Показать позицию и строку, на которой остановился Lark."""
    if getattr(getattr(error, "token", None), "type", None) == END_TOKEN:
        line = source.count("\n") + 1
        column = len(source.rsplit("\n", 1)[-1]) + 1
        return ConfigError(
            f"строка {line}, столбец {column}: неожиданный конец ввода"
        )
    where = f"строка {error.line}, столбец {error.column}"
    return ConfigError(
        f"{where}: синтаксическая ошибка\n{error.get_context(source).rstrip()}"
    )


class Values(Transformer_NonRecursive):
    """Преобразовать разобранные значения в числа, строки и словари."""

    @v_args(meta=True)
    def number(self, meta, children):
        """Получить целое число из лексемы."""
        try:
            return int(children[0])
        except ValueError as error:
            raise diagnostic(meta, "слишком длинное число") from error

    def string(self, children):
        """Убрать маркер @ и внешние кавычки."""
        return str(children[0])[2:-1]

    @v_args(meta=True)
    def entry(self, meta, children):
        """Сохранить координаты ключа для диагностики дубликатов."""
        name, value = children
        return str(name), value, meta

    def table(self, children):
        """Собрать словарь, отклоняя повтор ключа в одной таблице."""
        result = {}
        for name, value, meta in children:
            if name in result:
                raise diagnostic(meta, f"повтор ключа {name!r}")
            result[name] = value
        return result


def parse_config(source):
    """Разобрать документ и перевести ошибки в формат CLI."""
    try:
        tree = PARSER.parse(source)
        return Values().transform(tree)
    except UnexpectedInput as error:
        raise syntax_error(source, error) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from error
        raise
