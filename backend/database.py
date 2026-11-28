import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

current_dir = os.path.dirname(os.path.abspath(__file__))

# 优先使用环境变量中的数据库连接串（云端 MySQL），否则回退到本地 SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if not DATABASE_URL:
    DATABASE_URL = "sqlite:///" + os.path.join(current_dir, "system_data.db")

# 兼容部分平台给出的 mysql:// 或 postgres:// 写法
if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = "mysql+pymysql://" + DATABASE_URL[len("mysql://"):]
elif DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgres://"):]
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgresql://"):]

if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    engine = create_engine(DATABASE_URL, connect_args=connect_args)
else:
    # 云数据库连接可能因空闲被回收，开启连接前检测
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=280, future=True,
                           connect_args={"connect_timeout": 10})

    # 云端数据库配错时不至于让整站挂掉：连接失败自动退回本地 SQLite
    try:
        from sqlalchemy import text as _text
        with engine.connect() as _conn:
            _conn.execute(_text("SELECT 1"))
        print("[database] 已连接云数据库")
    except Exception as _exc:
        _sqlite_url = "sqlite:///" + os.path.join(current_dir, "system_data.db")
        print("[database] 云数据库连接失败，回退 SQLite: {}".format(_exc))
        engine = create_engine(_sqlite_url, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
