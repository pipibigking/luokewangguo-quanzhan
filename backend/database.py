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
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=280, future=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
