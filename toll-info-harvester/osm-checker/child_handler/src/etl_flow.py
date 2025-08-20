from pathlib import Path

from .osm_extractor import OsmExtractor
from .osm_logger import get_logger

LOG_FILE_PATH = Path(__file__).resolve().parent / "osm_run_log.log"


def etl(event_dict):
    osm_logger = get_logger(log_file_path=LOG_FILE_PATH)
    extractor = OsmExtractor(
        event_dict=event_dict,
        osm_logger=osm_logger,
    )
    extractor.run()
