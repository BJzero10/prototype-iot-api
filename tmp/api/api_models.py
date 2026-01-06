from typing import Any, Optional
from pydantic import BaseModel as BsMod, computed_field, Field
from models import Source, DataType
from datetime import datetime
import math

def convert_datetime_to_common_str(dt: datetime) -> str:
    str_time = dt.strftime('%Y-%m-%dT%H:%M:%S%z')
    t_pos = str_time.find("T")
    if (str_time.find("+", t_pos)==-1 and str_time.find("-", t_pos)==-1): str_time += '+0000'
    return str_time

class BaseModel(BsMod):
    class Config:
        json_encoders = {
            # custom output conversion for datetime
            datetime: convert_datetime_to_common_str
        }
    pass


class SourceSendedData(BaseModel):
    # INT_FASE: Any = None
    # TENSION_FASE: Any = None
    # POTENCIA_ACT: Any = None
    # ENERGIA: Any = None
    corriente: Any
    voltaje: Any
    potencia: Any
    energia: Any

class SourceShow(BaseModel):
    name: str | None = None
    key: str

class ConfigSimple(BaseModel):
    name: str
    key: str
    magnitude: int|None = None

class ValueShow(BaseModel):
    val: float|int
    max: Any|None = None
    min: Any|None = None
    avg: Any|None = None
    num: Any|None = None
    created_at: datetime
    updated_at: datetime
    config: ConfigSimple|None = Field(default=None, exclude=True)

    @computed_field(return_type=float|int)
    @property
    def display_value(self):
        return self.val if self.config is None or not self.config.magnitude else math.prod([math.pow(10, self.config.magnitude), self.val])

class HistoryDownload(BaseModel):
    history: dict[str, ValueShow]
    start: datetime
    end: datetime

class TypeShow(BaseModel):
    name: str|None = None
    key: str
    unsigned: bool | None = None
    is_incremental: bool | None = None
    is_fluctuating: bool | None = None

class ConfigShow(BaseModel):
    name: str
    key: str
    # data_type_id: int
    # min: int|None = None
    # max: int|None = None
    prefix: str|None = None
    sufix: str|None = None
    # priority: int|None = None
    interval_update: int
    magnitude: int|None = None

    data_type: TypeShow
    data_item: ValueShow | None = None

class SourceShowData(BaseModel):
    source: SourceShow
    configs: list[ConfigShow]
    extra: Any = None