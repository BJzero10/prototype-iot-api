from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, TIMESTAMP, Column, SQLModel, text, FetchedValue, Relationship, UniqueConstraint, Date
from sqlalchemy import DateTime, func, String, JSON
from uuid import UUID, uuid4

def convert_datetime_to_common_str(dt: datetime) -> datetime:
    return dt.strftime('%Y-%m-%d %H:%M:%S')

class TimeStampMixin(SQLModel):
    """Timestamping mixin"""

    # created_at: Optional[datetime] = Field(
    #     default=None,
    #     sa_column=Column(
    #     TIMESTAMP(timezone=True),
    #     nullable=False,
    #     server_default=text("CURRENT_TIMESTAMP"),
    # ))
    # created_at: datetime = Field(
    #     default_factory=datetime.now,
    # )
    # created_at._creation_order = 9998
    # updated_at: Optional[datetime] = Field(
    #     default=None,
    #     sa_column=Column(
    #         TIMESTAMP(timezone=True),
    #         nullable=False,
    #         server_default=text("CURRENT_TIMESTAMP"),
    #         # server_onupdate=FetchedValue(),
    #     )
    # )
    # updated_at: datetime = Field(
    #     sa_column=Column(DateTime, onupdate=func.now())
    # )
    # updated_at._creation_order = 9998
    created_at: datetime = Field(
        sa_type=TIMESTAMP(timezone=True),
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
        nullable=False,
    )
    updated_at: Optional[datetime] = Field(
        sa_type=TIMESTAMP(timezone=True),
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP"), "onupdate": func.now(), "server_onupdate": FetchedValue()},
        nullable=False,
    )
    # class Config:
    #     json_encoders = {
    #         # custom output conversion for datetime
    #         datetime: convert_datetime_to_common_str
    #     }
    
class DataType(TimeStampMixin, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: Optional[str] = None
    key: str = Field(unique=True, index=True)
    configs: list["DataConfig"] = Relationship(back_populates="data_type")
    db_data_type: Optional[str] = Field(default=None)
    unsigned: bool = Field(default=False)
    is_incremental: Optional[bool] = None # computed
    is_fluctuating: Optional[bool] = None # computed

class DataConfig(TimeStampMixin, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    key: str = Field(default_factory=uuid4, unique=True, index=True)
    data_type_id: int = Field(foreign_key="datatype.id")
    data_type: Optional[DataType] = Relationship(back_populates="configs")
    min: Optional[int] = None
    max: Optional[int] = None
    prefix: Optional[str] = None
    sufix: Optional[str] = None
    priority: Optional[int] = None
    interval_update: int # in seconds
    magnitude: Optional[int] = None

class Source(TimeStampMixin, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: Optional[str] = None
    key: str = Field(default_factory=uuid4, unique=True, index=True)
    api_key: Optional[str] = Field(default=None, exclude=True)

class DataItem(SQLModel):
    id: int | None = Field(default=None, primary_key=True)
    data_config_id: int = Field(foreign_key="dataconfig.id")
    source_id: int = Field(foreign_key="source.id")
    data: dict = Field(sa_type=JSON)

class DataItemCurrent(TimeStampMixin, DataItem, table=True):
    __table_args__ = (UniqueConstraint('data_config_id', 'source_id', name="unique_config_source"),)
    created_at: datetime = Field(
        sa_type=TIMESTAMP(timezone=True),
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
        nullable=False,
        index=True,
    )

class DataItemHistory(TimeStampMixin, DataItem, table=True):
    id: Optional[UUID] = Field(default_factory=uuid4, primary_key=True)
    created_at: datetime = Field(
        sa_type=TIMESTAMP(timezone=True),
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
        nullable=False,
        index=True,
    )

class DataItemHistoryByDay(TimeStampMixin, DataItem, table=True):
    __table_args__ = (UniqueConstraint('data_config_id', 'source_id', 'date', name="unique_config_source_date"),)
    id: Optional[UUID] = Field(default_factory=uuid4, primary_key=True)
    date: datetime = Field(
        sa_type=Date,
        default=None,
        nullable=False,
        index=True,
    )