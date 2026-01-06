import logging
from collections.abc import Generator
from sqlmodel import create_engine, inspect, Session, text
from starlette.requests import Request
from fastapi import Depends
from typing import Annotated
import config

log = logging.getLogger(__name__)

engine = create_engine(
    config.SQLALCHEMY_DATABASE_URI,
    pool_size=config.DATABASE_ENGINE_POOL_SIZE,
    max_overflow=config.DATABASE_ENGINE_MAX_OVERFLOW,
    pool_pre_ping=config.DATABASE_ENGINE_POOL_PING,
    echo=config.SQLALCHEMY_ECHO
)

# SessionLocal = sessionmaker(bind=engine)
def get_db() -> Generator[Session, None, None]:
    with Session(engine) as session:
        if not config.SQLALCHEMY_NO_TIMEZONE:
            for _ in range(3):
                try:
                    session.exec(text("SET time_zone = 'America/Lima';"))
                    session.commit()
                    break
                except Exception as e:
                    log.error(f"Error [Session:DB] - {str(e)}")
                    session.rollback()
        yield session


DbSession = Annotated[Session, Depends(get_db)]

DEFAULT_CONFIG_KEYS = {
    "corriente": 'corriente_main',
    "potencia": 'potencia_main',
    "voltaje": 'voltaje_main',
    "energia": 'energia_main'
}

def init_db(session: Session) -> None:
    import models
    # Tables should be created with Alembic migrations
    # But if you don't want to use migrations, create
    # the tables un-commenting the next lines
    from sqlmodel import SQLModel, select

    # from app.core.engine import engine
    # This works because the models are already imported and registered from app.models

    # source = session.exec(select(models.Source)).one()
    # source.key = 'module-8'
    # session.add(source)
    # session.commit()
    # return None
    
    # SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)

    uincremental = models.DataType(name="Incremental Unsigned", key="u_incremental", unsigned=True, db_data_type="double", is_incremental=True)
    ufluctuante = models.DataType(name="Fluctuante Unsigned", key="u_fluctuante", unsigned=True, db_data_type="float", is_fluctuating=True)

    session.add(uincremental)
    session.add(ufluctuante)
    session.commit()

    corriente = models.DataConfig(name="Corriente", key="corriente_main", data_type_id=ufluctuante.id, sufix="A", interval_update=10)
    potencia = models.DataConfig(name="Potencia", key="potencia_main", data_type_id=ufluctuante.id, sufix="W", interval_update=10)
    voltaje = models.DataConfig(name="Voltaje", key="voltaje_main", data_type_id=ufluctuante.id, sufix="V", interval_update=10)
    energia = models.DataConfig(name="Energía", key="energia_main", data_type_id=uincremental.id, sufix="Wh", interval_update=60*5)

    session.add(corriente)
    session.add(potencia)
    session.add(voltaje)
    session.add(energia)
    session.commit()

    source = models.Source(name="Módulo Principal Prototype", key="module-8")

    session.add(source)
    session.commit()

