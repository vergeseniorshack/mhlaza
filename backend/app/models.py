# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""SQLAlchemy ORM 模型。"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Date, Text, DateTime, Float, Index
from .db import Base


class SsqDraw(Base):
    __tablename__ = "ssq_draws"
    id = Column(Integer, primary_key=True)
    issue = Column(String, unique=True, nullable=False, index=True)
    draw_date = Column(Date, nullable=False, index=True)
    red = Column(Text, nullable=False)        # JSON 数组字符串，6 个红球
    blue = Column(Integer, nullable=False)    # 1 个蓝球
    sales = Column(Text, nullable=True)
    pool = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("ix_ssq_date", "draw_date"),)


class DltDraw(Base):
    __tablename__ = "dlt_draws"
    id = Column(Integer, primary_key=True)
    issue = Column(String, unique=True, nullable=False, index=True)
    draw_date = Column(Date, nullable=False, index=True)
    front = Column(Text, nullable=False)      # JSON 数组字符串，5 个前区
    back = Column(Text, nullable=False)       # JSON 数组字符串，2 个后区
    sales = Column(Text, nullable=True)
    pool = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("ix_dlt_date", "draw_date"),)


class Strategy(Base):
    __tablename__ = "strategies"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    game_type = Column(String, nullable=False)     # 'ssq' | 'dlt'
    kind = Column(String, nullable=False)          # hot/cold/fixed/random/composite/kilkeep
    params = Column(Text, nullable=False)          # JSON 字符串
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Recommendation(Base):
    __tablename__ = "recommendations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    game_type = Column(String, nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    numbers = Column(Text, nullable=False)          # JSON：5 注
    algorithm = Column(Text, nullable=True)
    note = Column(Text, nullable=True)


class Game(Base):
    __tablename__ = "games"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    game_mode = Column(String, nullable=False)      # ssq | dlt | both
    initial_balance = Column(Float, nullable=False)
    balance = Column(Float, nullable=False)
    next_index = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="active")  # active | finished
    seed = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GameBet(Base):
    __tablename__ = "game_bets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(Integer, nullable=False, index=True)
    draw_id = Column(Integer, nullable=False)        # 对应开奖记录 id
    game_type = Column(String, nullable=False)
    ticket = Column(Text, nullable=False)            # JSON：{front:[], back:[]}
    cost = Column(Float, nullable=False)
    matched = Column(Text, nullable=True)            # JSON：{front_hits, back_hits}
    tier = Column(Integer, nullable=True)
    winnings = Column(Float, nullable=True)
    reveal_date = Column(String, nullable=True)
    reveal_issue = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)