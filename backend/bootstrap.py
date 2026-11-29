# -*- coding: utf-8 -*-
"""云端首次启动时建表并导入初始数据（幂等：仅在表为空时导入）。"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import inspect, text  # noqa: E402

import models  # noqa: E402,F401  确保模型注册到 Base
from database import Base, SessionLocal, engine  # noqa: E402

SEED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seed', 'seed.json')


def q(name: str) -> str:
    """按数据库方言给标识符加引号。"""
    return engine.dialect.identifier_preparer.quote(name)


def ensure_columns():
    """为已存在的旧表补齐缺失列（MySQL / PostgreSQL / SQLite 通用）。"""
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if not inspector.has_table(table.name):
                continue
            existing = {c['name'] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in existing:
                    continue
                col_type = column.type.compile(dialect=engine.dialect)
                default = ''
                if column.default is not None and getattr(column.default, 'arg', None) is not None:
                    arg = column.default.arg
                    if isinstance(arg, str):
                        default = " DEFAULT '{}'".format(arg.replace("'", "''"))
                    elif isinstance(arg, bool):
                        default = ' DEFAULT {}'.format(1 if arg else 0)
                    elif isinstance(arg, (int, float)):
                        default = ' DEFAULT {}'.format(arg)
                try:
                    conn.execute(text('ALTER TABLE {} ADD COLUMN {} {} NULL{}'.format(
                        q(table.name), q(column.name), col_type, default)))
                    print('[bootstrap] 补列 {}.{}'.format(table.name, column.name))
                except Exception as exc:  # 列已存在等情况忽略
                    print('[bootstrap] 跳过 {}.{}: {}'.format(table.name, column.name, exc))


def coerce_rows(table, rows):
    """按列类型转换 seed.json 的值：PostgreSQL 的 boolean 列不接受 1/0，必须是 True/False。"""
    coerced = []
    for row in rows:
        new_row = {}
        for key, value in row.items():
            column = table.columns.get(key)
            if column is None or value is None:
                new_row[key] = value
                continue
            try:
                py_type = column.type.python_type
            except (NotImplementedError, AttributeError):
                py_type = None
            if py_type is bool:
                new_row[key] = bool(int(value)) if not isinstance(value, bool) else value
            elif py_type is int:
                new_row[key] = int(value)
            elif py_type is datetime.datetime:
                if isinstance(value, datetime.datetime):
                    new_row[key] = value
                else:
                    try:
                        new_row[key] = datetime.datetime.fromisoformat(str(value))
                    except ValueError:
                        new_row[key] = value
            else:
                new_row[key] = value
        coerced.append(new_row)
    return coerced


def seed_data():
    if not os.path.exists(SEED_FILE):
        print('[bootstrap] 未找到 seed.json，跳过初始数据导入')
        return
    with open(SEED_FILE, encoding='utf-8') as f:
        data = json.load(f)

    session = SessionLocal()
    try:
        for model in Base.metadata.sorted_tables:
            name = model.name
            rows = data.get(name)
            if not rows:
                continue
            try:
                count = session.execute(text('SELECT COUNT(*) FROM {}'.format(q(name)))).scalar()
                if count and count > 0:
                    print('[bootstrap] {} 已有 {} 条，跳过'.format(name, count))
                    continue
                rows = coerce_rows(model, rows)
                cols = ', '.join(q(c) for c in rows[0].keys())
                marks = ', '.join(':{}'.format(c) for c in rows[0].keys())
                stmt = text('INSERT INTO {} ({}) VALUES ({})'.format(q(name), cols, marks))
                session.execute(stmt, rows)
                session.commit()
                print('[bootstrap] 导入 {} 条 {}'.format(len(rows), name))
            except Exception as exc:  # 单表失败不影响其他表，错误打到启动日志
                session.rollback()
                print('[bootstrap] 导入 {} 失败: {}'.format(name, exc))
    finally:
        session.close()


def main():
    Base.metadata.create_all(bind=engine)
    ensure_columns()
    seed_data()
    print('[bootstrap] 完成')


if __name__ == '__main__':
    main()
