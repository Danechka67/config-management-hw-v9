"""Чтение учебной конфигурации из stdin и запись YAML по ключу -o."""

import argparse
from pathlib import Path
import sys

import yaml

from src.config import ConfigError, parse_config

OK = 0
ERROR = 1


def to_yaml(source):
    """Преобразовать значения учебной конфигурации в YAML."""
    return yaml.safe_dump(parse_config(source), allow_unicode=True,
                          sort_keys=False, default_flow_style=False)


def main(argv=None):
    """Прочитать UTF-8 из stdin, выполнить перевод и записать YAML."""
    parser = argparse.ArgumentParser(description="Конфигурация → YAML")
    parser.add_argument("-o", "--output", required=True, type=Path,
                        help="путь к выходному файлу YAML")
    options = parser.parse_args(argv)
    try:
        source = sys.stdin.buffer.read().decode("utf-8-sig")
        result = to_yaml(source)
        options.output.write_text(result, encoding="utf-8")
    except (OSError, UnicodeError, ConfigError, yaml.YAMLError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return ERROR
    except RecursionError:
        print("Ошибка: слишком большая вложенность для YAML", file=sys.stderr)
        return ERROR
    return OK


if __name__ == "__main__":
    raise SystemExit(main())
