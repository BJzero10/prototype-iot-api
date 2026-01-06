import logging

from sqlmodel import Session, SQLModel, select

from datetime import datetime
from config import TZ
from api.utils import newOrUpdateDataValues
from time import time

from db import engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def update_db(session: Session):
    from models import DataItemHistoryByDay, DataItemHistory, DataType, DataConfig

    types:list[DataType] = session.exec(select(DataType)).all()
    configs_list:list[DataConfig] = session.exec(select(DataConfig)).all()

    config_dict:dict[int|str, DataConfig] = dict()

    for config in configs_list:
        config_dict[config.id] = config

    now = datetime.now(TZ)

    first_day = session.exec(select(DataItemHistoryByDay).order_by(DataItemHistoryByDay.date.asc())).first()

    before_datetime = first_day.created_at if first_day else now

    batch_size = 1000
    offset = 0

    curr_time = time()

    while curr_time+65>time():
        data_history = None
        statement = select(DataItemHistory).where(DataItemHistory.created_at<before_datetime).order_by(DataItemHistory.created_at.asc())
        statement = statement.limit(batch_size).offset(offset)
        data_history = session.exec(statement).all()

        if not data_history:
            break

        for item in data_history:
            source_id = item.source_id
            config_id = item.data_config_id

            now = item.created_at
            now_only_date = datetime(now.year, now.month, now.day, tzinfo=TZ)
            val = item.data.get("avg") if item.data.get("avg") else item.data.get("val")
            conf = config_dict[config_id]
            
            try:
                day_history = session.exec(select(DataItemHistoryByDay).where(DataItemHistoryByDay.source_id==source_id, DataItemHistoryByDay.data_config_id==config_id, DataItemHistoryByDay.date==now_only_date.date())).one()
            except:
                day_history = DataItemHistoryByDay(data_config_id=config_id, source_id=source_id, date=now_only_date.date())
            day_data = newOrUpdateDataValues(day_history.data, val, conf.data_type)
            
            day_data.setdefault("hours", dict())
            hour_str = str(now.hour)
            hour_data = newOrUpdateDataValues(day_data["hours"].get(hour_str), val, conf.data_type)
            day_data["hours"][hour_str] = hour_data

            day_history.data = day_data
            session.add(day_history)
            session.commit()
        
        if len(data_history) < batch_size:
            break

def init() -> None:
    with Session(engine) as session:
        update_db(session)


def main() -> None:
    logger.info("Updating DB")
    init()
    logger.info("Updated DB")


if __name__ == "__main__":
    main()