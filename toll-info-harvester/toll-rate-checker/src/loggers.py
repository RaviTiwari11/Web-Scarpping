import contextvars
import logging

event_region_var = contextvars.ContextVar("event_region", default="_")
event_id_var = contextvars.ContextVar("event_id", default="_")
event_country_var = contextvars.ContextVar("event_country", default="_")


class ContextFilter(logging.Filter):
    def filter(self, record):
        record.event_region = event_region_var.get()
        record.event_id = event_id_var.get()
        record.event_country = event_country_var.get()
        return True


def get_logger(name=__name__):
    logger = logging.getLogger(name)

    if not logger.handlers:
        LOG_FORMAT = "%(asctime)s - [%(levelname)s] - [%(event_region)s|%(event_id)s|%(event_country)s] - (%(filename)s).%(funcName)s - %(message)s"
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

    logger.addFilter(ContextFilter())
    return logger
