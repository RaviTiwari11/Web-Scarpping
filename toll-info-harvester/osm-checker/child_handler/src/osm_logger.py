import logging

LOG_FORMAT = "%(asctime)s - [%(levelname)s] - (%(filename)s).%(funcName)s - %(message)s"


def get_file_handler(level, log_file_path):
    file_handler = logging.FileHandler(log_file_path, mode="w")
    file_handler.setLevel(level)
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    return file_handler


def get_stream_handler(level):
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(level)
    stream_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    return stream_handler


def get_logger(
    log_file_path,
    logger_level=logging.INFO,
    file_handler_level=logging.INFO,
    stream_handler_level=logging.INFO,
):
    logger = logging.getLogger(__name__)
    logger.setLevel(logger_level)
    # logger.addHandler(get_file_handler(file_handler_level, log_file_path))
    logger.addHandler(get_stream_handler(stream_handler_level))
    return logger
