from enum import Enum


class ApiEnum(str, Enum):
    def __str__(self) -> str:
        return str.__str__(self)

class Environment(str, Enum):
    LOCAL = "LOCAL"
    TESTING = "TESTING"
    STAGING = "STAGING"
    PRODUCTION = "PRODUCTION"

    @property
    def is_debug(self):
        return self in (self.LOCAL, self.STAGING, self.TESTING)

    @property
    def is_testing(self):
        return self == self.TESTING

    @property
    def is_deployed(self) -> bool:
        return self in (self.STAGING, self.PRODUCTION)
    
class HistoryGroup(ApiEnum):
    latest = "latest"
    hour = "hour"
    day = "day"
    week = "week"
    month = "month"
    year = "year"

    @property
    def is_latest(self):
        return self is HistoryGroup.latest
    @property
    def is_hour(self):
        return self is HistoryGroup.hour
    @property
    def is_day(self):
        return self is HistoryGroup.day
    @property
    def is_week(self):
        return self is HistoryGroup.week
    @property
    def is_month(self):
        return self is HistoryGroup.month
    @property
    def is_year(self):
        return self is HistoryGroup.year

class HistoryCustomInvertal(ApiEnum):
    latest = "latest"
    current = "current"