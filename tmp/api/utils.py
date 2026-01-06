from datetime import datetime
from enums import HistoryGroup
from config import TZ
from models import DataType
from time import time

def getStrFormatToKeyStrFromCreatedAtDataItem(group: HistoryGroup):
    if group.is_latest: return "%Y-%m-%d %H:%M"
    if group.is_hour: return "%Y-%m-%d %H:%M"
    if group.is_day: return "%Y-%m-%d %H"
    if group.is_week: return "%Y-%m-%d"
    if group.is_month: return "%Y-%m-%d"
    if group.is_year: return "%Y-%m"
    return "%Y-%m-%d %H:%M:%S"

def getGroupCreatedFromItemCreated(group: HistoryGroup, dt: datetime):
    if group.is_hour: return datetime(dt.year, dt.month, dt.day, dt.hour, dt.minute, tzinfo=TZ)
    if group.is_day: return datetime(dt.year, dt.month, dt.day, dt.hour, tzinfo=TZ)
    if group.is_week: return datetime(dt.year, dt.month, dt.day, tzinfo=TZ)
    if group.is_month: return datetime(dt.year, dt.month, dt.day, tzinfo=TZ)
    if group.is_year: return datetime(dt.year, dt.month, 1, tzinfo=TZ)
    return datetime(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second, tzinfo=TZ)

def reduceDataValues(curr_data: dict, result_data: dict|None, data_type: DataType):
    if data_type.is_fluctuating:
        val = curr_data.get("val")
        if not result_data: result_data = dict(val=[], min=val, max=val, avg=val, num=1)
        # result_data = results.get(minute_str, dict(val=[], min=0, max=0, avg=0, num=0))
        min_val=curr_data.get("min", val)
        max_val=curr_data.get("max", val)
        num=curr_data.get("num", 1)
        avg=curr_data.get("avg")
        if avg is None:
            avg=val
            num=1
        result_data["val"].append(val)
        avg = ((result_data.get("avg") * result_data.get("num")) + (avg*num)) / (num + result_data.get("num"))
        num = num + result_data.get("num")
        result_data.update(avg=avg, num=num, min=min(min_val, result_data.get("min")), max=max(max_val, result_data.get("max")))
    else:
        if not result_data: result_data = dict(val=0)
        val = curr_data.get("val")
        result_data["val"] = max(val, result_data["val"])
    return result_data

def newOrUpdateDataValues(current_item_data: dict|None, val: float|int, data_type: DataType):
    data = dict()
    if current_item_data: data.update(**current_item_data)
    if data_type.is_fluctuating:
        min_val = data.get("min", val)
        max_val = data.get("max", val)
        num_vals = max(data.get("num", 0), 0)
        avg_val = (data.get("avg", val) * num_vals + val) / (num_vals + 1)
        data.update(val=val,min=min(min_val, val), max=max(max_val, val), avg=avg_val, num=num_vals+1)
    else:
        data.update(val=val)
    return data