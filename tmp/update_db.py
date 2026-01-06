import logging

from sqlmodel import Session, SQLModel

from db import engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def update_db(seesion: Session):
    import models
    SQLModel.metadata.create_all(engine)

def init() -> None:
    with Session(engine) as session:
        update_db(session)


def main() -> None:
    logger.info("Updating DB")
    init()
    logger.info("Updated DB")


if __name__ == "__main__":
    main()