import logging
import os
from logging.handlers import TimedRotatingFileHandler

def setup_logging(log_dir="logs"):
    os.makedirs(log_dir, exist_ok=True)

    log_files = {
        "trades": os.path.join(log_dir, "trades.log"),
        "errors": os.path.join(log_dir, "errors.log"),
        "system": os.path.join(log_dir, "system.log"),
    }

    loggers = {}
    for name, file_path in log_files.items():
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)

        # Timed rotating file handler (new file every midnight, keep 7 backups)
        fh = TimedRotatingFileHandler(file_path, when="midnight", interval=1, backupCount=7)
        fh.setLevel(logging.INFO)

        # Console handler (optional)
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)

        # Formatter
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)

        # Add handlers
        logger.addHandler(fh)
        logger.addHandler(ch)

        loggers[name] = logger

    return loggers
