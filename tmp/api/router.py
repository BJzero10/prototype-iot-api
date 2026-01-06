import logging
from typing import List, Optional, Annotated, Tuple

from fastapi import APIRouter, Depends, HTTPException

from pydantic import BaseModel
from starlette.responses import JSONResponse
from starlette.status import HTTP_400_BAD_REQUEST
from sqlmodel import select
from .api_models import SourceSendedData, SourceShowData, ConfigShow, ValueShow, HistoryDownload, ConfigSimple
from models import (
    Source,
    DataConfig,
    DataType,
    DataItemCurrent,
    DataItemHistory,
    DataItemHistoryByDay,
)
from config import WS_USE_NODE, NODE_API, WITH_HISTORY_DATA, TZ
import json
from db import DbSession, DEFAULT_CONFIG_KEYS
from manager import WsManager, WsIoManager
from dateutil.parser import parse
from dateutil.relativedelta import relativedelta
from datetime import datetime, timedelta
from enums import HistoryGroup, HistoryCustomInvertal
from .utils import (
    getStrFormatToKeyStrFromCreatedAtDataItem, getGroupCreatedFromItemCreated,
    reduceDataValues,
    newOrUpdateDataValues,
)
from time import time

log = logging.getLogger(__name__)

class ErrorMessage(BaseModel):
    msg: str

class ErrorResponse(BaseModel):
    detail: Optional[List[ErrorMessage]]

class InsertedResponse(BaseModel):
    status: str
    ok: bool
    updated: bool = False


api_router = APIRouter(
    default_response_class=JSONResponse,
    responses={
        201: {"model": InsertedResponse},
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)

@api_router.get("/healthcheck", include_in_schema=False)
def healthcheck():
    return {"status": "ok"}

def getSource(source_key: str, session: DbSession) -> Source | None:
    source = session.exec(select(Source).where(Source.key == source_key)).first()
    return source

def getSourceThow(source: Annotated[Source | None, Depends(getSource)]) -> Source:
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return source

def getConfigDataThow(config_key: str, session: DbSession) -> Source:
    config = session.exec(select(DataConfig).where(DataConfig.key == config_key)).first()
    if not config:
        raise HTTPException(status_code=404, detail="Data config not found")
    return config

def dataItemToShowDict(item: DataItemCurrent|DataItemHistory, config: ConfigShow|ConfigSimple|DataConfig|None = None) -> dict:
    return dict(**item.model_dump(), **item.data, config=config and config.model_dump())

@api_router.post("/source/{source_key}/data")
async def insert_data_source(source_key: str, source: Annotated[Source | None, Depends(getSource)], source_data: SourceSendedData, ws_manager: WsManager, ws_io: WsIoManager, session: DbSession) -> InsertedResponse:
    updated = False
    items:dict = {}
    now = datetime.now(TZ)
    now_only_date = datetime(now.year, now.month, now.day, tzinfo=TZ)
    curr_time = now.timestamp()
    if source:
        configs:list[DataConfig] = session.exec(select(DataConfig)).all()
        for conf in configs:
            val = None
            if conf.key == DEFAULT_CONFIG_KEYS["corriente"]:
                val = source_data.corriente
            elif conf.key == DEFAULT_CONFIG_KEYS["voltaje"]:
                val = source_data.voltaje
            elif conf.key == DEFAULT_CONFIG_KEYS["potencia"]:
                val = source_data.potencia
            elif conf.key == DEFAULT_CONFIG_KEYS["energia"]:
                val = source_data.energia
            if val is not None and isinstance(val, (int, float)):
                try:
                    current_item = session.exec(select(DataItemCurrent).where(DataItemCurrent.source_id==source.id, DataItemCurrent.data_config_id==conf.id)).one()
                except:
                    current_item = DataItemCurrent(data_config_id=conf.id, source_id=source.id)
                data = dict()
                if current_item.data: data.update(**current_item.data)
                data.update(val=val)
                if conf.data_type.is_fluctuating:
                    min_val = data.get("min", val)
                    max_val = data.get("max", val)
                    num_vals = max(data.get("num", 0), 0)
                    avg_val = (data.get("avg", val) * num_vals + val) / (num_vals + 1)
                    data.update(min=min(min_val, val), max=max(max_val, val), avg=avg_val, num=num_vals+1)

                if WITH_HISTORY_DATA:
                    init_at = data.get('init_at', 0)
                    if init_at + conf.interval_update <= curr_time:
                        data['init_at'] = curr_time
                        history_item = DataItemHistory(data_config_id=conf.id, source_id=source.id, data=data.copy())
                        session.add(history_item)
                        if conf.data_type.is_fluctuating:
                            data.update(min=val, max=val, num=1, avg=val)
                    try:
                        day_history = session.exec(select(DataItemHistoryByDay).where(DataItemHistoryByDay.source_id==source.id, DataItemHistoryByDay.data_config_id==conf.id, DataItemHistoryByDay.date==now_only_date.date())).one()
                    except:
                        day_history = DataItemHistoryByDay(data_config_id=conf.id, source_id=source.id, date=now_only_date.date())
                    day_data = newOrUpdateDataValues(day_history.data, val, conf.data_type)
                    
                    day_data.setdefault("hours", dict())
                    hour_str = str(now.hour)
                    hour_data = newOrUpdateDataValues(day_data["hours"].get(hour_str), val, conf.data_type)
                    day_data["hours"][hour_str] = hour_data

                    day_history.data = day_data
                    session.add(day_history)
                
                data.setdefault('init_at', curr_time)
                current_item.data = data

                session.add(current_item)
                try:
                    session.commit()
                    updated = True
                    session.refresh(current_item)
                    # print("dataItemToShowDict(current_item, conf)", conf.key, conf.model_dump_json())
                    if conf.key: pass
                    items[conf.key] = json.loads(ValueShow(**dataItemToShowDict(current_item, conf)).model_dump_json())
                except:
                    pass
    if updated:
        # print("EMIT data_source:updated", items)
        if WS_USE_NODE:
            import requests
            try:
                response = requests.post(f"{NODE_API}/update_source", json=items, timeout=1)
            except Exception as e:
                print(f"Error REQ: {str(e)}")
        await ws_io.emit("data_source:updated", items)
    
    text = f"{source_data!r} [{str(curr_time)}]" if updated else f"try #[{source_key}]: {source_data!r} [{str(curr_time)}]"
    
    await ws_manager.broadcast(text)

    return InsertedResponse(ok=True, status="ok", updated=updated)

@api_router.get("/source/{source_key}/show_data")
async def show_data_source(source: Annotated[Source, Depends(getSourceThow)], session: DbSession) -> SourceShowData:
    types:list[DataType] = session.exec(select(DataType)).all()
    values_item:list[DataItemCurrent] = session.exec(select(DataItemCurrent).where(DataItemCurrent.source_id == source.id)).all()
    configs:list[DataConfig] = session.exec(select(DataConfig)).all()
    def getConfigShow(c: DataConfig) -> ConfigShow:
        nonlocal values_item
        value = [val for val in values_item if val.data_config_id==c.id]
        if value:
            value = value[0]
            value = dataItemToShowDict(value, c)
        else:
            value = None
        new_c = ConfigShow(**c.model_dump(), data_type=c.data_type.model_dump(), data_item=value)
        return new_c
    # configs = [ConfigShow(**c.model_dump(), data_type=c.data_type.model_dump()) for c in configs]
    configs = list(map(getConfigShow, configs))
    return SourceShowData(source=source.model_dump(), configs=configs)

def getStartAndEndDateFromEnd(end: datetime, group: HistoryGroup, set_current:bool = False, interval: HistoryCustomInvertal = None) -> Tuple[datetime, datetime]:
    if group is HistoryGroup.latest:
        start = end - timedelta(minutes=30)
    elif group is HistoryGroup.hour:
        if set_current:
            end = end + timedelta(hours=1)
            end = datetime(end.year, end.month, end.day, end.hour, tzinfo=TZ)
        start = end - timedelta(hours=1)
        # if interval is HistoryCustomInvertal.latest: start = start + timedelta(minutes=2) - timedelta(seconds=start.second, microseconds=start.microsecond)
    elif group is HistoryGroup.day:
        if set_current:
            end = end + timedelta(days=1)
            end = datetime(end.year, end.month, end.day, tzinfo=TZ)
        start = end - timedelta(days=1)
        # if interval is HistoryCustomInvertal.latest: start = start + timedelta(hours=1) - timedelta(minutes=start.minute, seconds=start.second, microseconds=start.microsecond)
    elif group is HistoryGroup.week:
        if set_current:
            weekday = end.weekday()
            end = end + timedelta(days=7 - weekday)
            end = datetime(end.year, end.month, end.day, tzinfo=TZ)
        start = end - timedelta(weeks=1)
        if interval is HistoryCustomInvertal.latest: start = start + timedelta(days=1)
    elif group is HistoryGroup.month:
        if set_current:
            end = end + relativedelta(months=1)
            end = datetime(end.year, end.month, 1, tzinfo=TZ)
        start = end - relativedelta(months=1)
        if interval is HistoryCustomInvertal.latest: start = start + timedelta(days=1)
    elif group is HistoryGroup.year:
        if set_current:
            end = datetime(end.year+1, 1, 1, tzinfo=TZ)
        start = end - relativedelta(years=1)
        if interval is HistoryCustomInvertal.latest: start = start + relativedelta(months=1) - timedelta(days=start.day-1)
    return (start, end)

def getOnlyDate(dt: datetime) -> datetime:
    return datetime(dt.year, dt.month, dt.day, tzinfo=TZ)

@api_router.get("/source/{source_key}/config/{config_key}")
async def getSourceDataHistoryGroup(source: Annotated[Source, Depends(getSourceThow)], config: Annotated[DataConfig, Depends(getConfigDataThow)], session: DbSession, group: HistoryGroup = HistoryGroup.latest, start: str|None=None, end: str|None=None, custom_interval: HistoryCustomInvertal|None=None) -> HistoryDownload:
    now = datetime.now(tz=TZ)
    now_only_date = getOnlyDate(now)
    if not custom_interval:
        custom_interval = HistoryCustomInvertal.latest
    if end:
        try:
            end_datetime = parse(end).astimezone(TZ)
        except:
            raise HTTPException(HTTP_400_BAD_REQUEST, f"end[{end}] incorrect format")
        if not start:
            start_datetime, end_datetime = getStartAndEndDateFromEnd(end_datetime, group=group, set_current=custom_interval==HistoryCustomInvertal.current)
        else:
            try:
                start_datetime = parse(start).astimezone(TZ)
            except:
                raise HTTPException(HTTP_400_BAD_REQUEST, f"start[{start}] incorrect format")
    else:
        end_datetime = datetime.now(tz=TZ)
        if custom_interval is HistoryCustomInvertal.latest:
            (start_datetime, end_datetime) = getStartAndEndDateFromEnd(end_datetime, group=group, interval=custom_interval)
        elif custom_interval is HistoryCustomInvertal.current:
            start_datetime, end_datetime = getStartAndEndDateFromEnd(end_datetime, group=group, set_current=True)
        else:
            raise HTTPException(HTTP_400_BAD_REQUEST, f"custom_interval[{custom_interval}] incorrect")
    
    if start_datetime + relativedelta(years=1, days=10) < end_datetime:
        raise HTTPException(HTTP_400_BAD_REQUEST, f"start_date[{start_datetime}] and end_date[{end_datetime}] (too long interval)")

    results:dict[str, ValueShow] = dict()

    # start_only_date = getOnlyDate(start_datetime)
    # end_only_date = getOnlyDate(end_datetime)
    # no_cached_date = now_only_date - timedelta(days=1)

    # is_no_chached_day = end_only_date>=no_cached_date and start_only_date<=no_cached_date

    minimum_groups = [HistoryGroup.hour, HistoryGroup.latest]
    is_minimum_group = group in minimum_groups
    
    str_to_key_from_created_at = getStrFormatToKeyStrFromCreatedAtDataItem(group)

    read_from_no_cached = is_minimum_group # or is_no_chached_day

    if True:
        # Inicializa el offset
        offset = 0
        batch_size = 1000

        init_time = time()

        with_equal = custom_interval is HistoryCustomInvertal.latest or group is HistoryGroup.latest or not custom_interval==HistoryCustomInvertal.current

        while init_time+3>time():
            data_history = None
            statement = None

            if read_from_no_cached:
                statement = select(DataItemHistory).where(DataItemHistory.source_id==source.id, DataItemHistory.data_config_id==config.id)
                statement = statement.where(DataItemHistory.created_at>=start_datetime).order_by(DataItemHistory.created_at.desc())
                if with_equal:
                    statement = statement.where(DataItemHistory.created_at<=end_datetime)
                else:
                    statement = statement.where(DataItemHistory.created_at<end_datetime)
            
            else:
                statement = select(DataItemHistoryByDay).where(DataItemHistoryByDay.source_id==source.id, DataItemHistoryByDay.data_config_id==config.id)
                statement = statement.where(DataItemHistoryByDay.date>=start_datetime.date()).order_by(DataItemHistoryByDay.date.desc())
                if with_equal:
                    statement = statement.where(DataItemHistoryByDay.date<=end_datetime.date())
                else:
                    statement = statement.where(DataItemHistoryByDay.date<end_datetime.date())

            statement = statement.limit(batch_size).offset(offset)
            data_history = session.exec(statement).all()

            if not data_history:
                break

            # if False and group is HistoryGroup.latest:
            #     for item in data_history:
            #         results[str(item.id)] = ValueShow(**dataItemToShowDict(item))
            # el
            if group is HistoryGroup.day:
                for day in data_history:
                    hours_dict:dict[str, dict] = day.data.get("hours", {})
                    for hour_str in hours_dict.keys():
                        main_date = datetime(day.date.year, day.date.month, day.date.day, int(hour_str))
                        key_str = main_date.strftime(str_to_key_from_created_at)
                        curr_data:dict = hours_dict[hour_str]
                        result_data = reduceDataValues(curr_data, results.get(key_str), config.data_type)
                        if not result_data.get("created_at"):
                            result_data["created_at"] = getGroupCreatedFromItemCreated(group, main_date)
                            result_data["updated_at"] = result_data["created_at"]
                        results[key_str] = result_data
            else:
                for item in data_history:
                    main_date = item.created_at if read_from_no_cached else item.date
                    key_str = main_date.strftime(str_to_key_from_created_at)
                    curr_data = item.data.copy()
                    result_data = reduceDataValues(curr_data, results.get(key_str), config.data_type)
                    if not result_data.get("created_at"):
                        result_data["created_at"] = getGroupCreatedFromItemCreated(group, main_date)
                        result_data["updated_at"] = result_data["created_at"]
                    results[key_str] = result_data
            
            if len(data_history)<batch_size:
                break
            offset += batch_size

    # print(f"start_date[{start_datetime}] and end_date[{end_datetime}]", custom_interval is HistoryCustomInvertal.latest or group is HistoryGroup.latest)
            
    # if not group is HistoryGroup.latest:
    for key, item in results.items():
        if config.data_type.is_fluctuating:
            item["val"] = item["val"][len(item["val"])//2]
        results[key] = ValueShow(**item, config=config.model_dump())
    return HistoryDownload(history=results, start=start_datetime, end=end_datetime)