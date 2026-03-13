"""
Logging system for Resume Customization System.

This module provides a centralized logging system with:
- Colored console output for better readability
- File logging with rotation
- Structured logging with context
- Different log levels for different components
"""

import logging
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime
from logging.handlers import RotatingFileHandler


# ANSI color codes for console output
class LogColors:
    """ANSI escape codes for colored terminal output."""

    RESET = "\033[0m"
    BOLD = "\033[1m"

    # Colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # Bright colors
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"


class ColoredFormatter(logging.Formatter):
    """
    Custom formatter that adds colors to console log output.

    Different log levels get different colors:
    - DEBUG: Cyan
    - INFO: Green
    - WARNING: Yellow
    - ERROR: Red
    - CRITICAL: Bright red + bold
    """

    # Map log levels to colors
    LEVEL_COLORS = {
        logging.DEBUG: LogColors.CYAN,
        logging.INFO: LogColors.GREEN,
        logging.WARNING: LogColors.YELLOW,
        logging.ERROR: LogColors.RED,
        logging.CRITICAL: LogColors.BRIGHT_RED + LogColors.BOLD,
    }

    def __init__(self, fmt: Optional[str] = None, datefmt: Optional[str] = None):
        """
        Initialize the colored formatter.

        Args:
            fmt: Log message format string
            datefmt: Date/time format string
        """
        super().__init__(fmt, datefmt)

    def format(self, record: logging.LogRecord) -> str:
        """
        Format the log record with colors.

        Args:
            record: The log record to format

        Returns:
            Formatted and colored log message
        """
        # Get the color for this log level
        color = self.LEVEL_COLORS.get(record.levelno, LogColors.RESET)

        # Color the level name
        original_levelname = record.levelname
        record.levelname = f"{color}{record.levelname}{LogColors.RESET}"

        # Format the message
        formatted = super().format(record)

        # Restore original level name (for other handlers)
        record.levelname = original_levelname

        return formatted


def setup_logger(
    name: str,
    log_dir: Optional[Path] = None,
    log_file: Optional[str] = None,
    console_level: int = logging.INFO,
    file_level: int = logging.DEBUG,
    max_bytes: int = 10 * 1024 * 1024,  # 10 MB
    backup_count: int = 5,
) -> logging.Logger:
    """
    Set up a logger with both console and file handlers.

    Args:
        name: Logger name (usually __name__ of the module)
        log_dir: Directory for log files (default: logs/)
        log_file: Log file name (default: {name}.log)
        console_level: Minimum level for console output (default: INFO)
        file_level: Minimum level for file output (default: DEBUG)
        max_bytes: Maximum log file size before rotation (default: 10MB)
        backup_count: Number of backup files to keep (default: 5)

    Returns:
        Configured logger instance

    Example:
        >>> logger = setup_logger(__name__)
        >>> logger.info("Application started")
        >>> logger.debug("Detailed debug information")
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)  # Capture all levels, handlers will filter

    # Prevent duplicate handlers if logger already exists
    if logger.handlers:
        return logger

    # Create formatters
    console_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    file_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    # Console handler with colors
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_handler.setFormatter(ColoredFormatter(console_format, date_format))
    logger.addHandler(console_handler)

    # File handler with rotation (if log_dir provided)
    if log_dir is not None:
        # Ensure log directory exists
        log_dir.mkdir(parents=True, exist_ok=True)

        # Default log file name
        if log_file is None:
            log_file = f"{name.replace('.', '_')}.log"

        log_path = log_dir / log_file

        # Rotating file handler (creates new file when size limit reached)
        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8"
        )
        file_handler.setLevel(file_level)
        file_handler.setFormatter(logging.Formatter(file_format, date_format))
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger by name, using the default configuration.

    This is a convenience function that uses the application's
    default logging configuration from the config system.

    Args:
        name: Logger name (usually __name__ of the module)

    Returns:
        Configured logger instance

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("Starting process")
    """
    # Import here to avoid circular dependency
    try:
        from src.config import get_config
        config = get_config()
        log_dir = config.paths.logs_dir
    except (ImportError, Exception):
        # Fallback if config not available
        log_dir = Path("logs")

    return setup_logger(
        name=name,
        log_dir=log_dir,
        console_level=logging.INFO,
        file_level=logging.DEBUG
    )


class LogContext:
    """
    Context manager for adding temporary context to log messages.

    This is useful for adding request IDs, user IDs, or other
    contextual information to all log messages within a block.

    Example:
        >>> logger = get_logger(__name__)
        >>> with LogContext(logger, job_id="J123"):
        ...     logger.info("Processing job")  # Will include job_id
        ...     do_work()
    """

    def __init__(self, logger: logging.Logger, **context):
        """
        Initialize the log context.

        Args:
            logger: The logger to add context to
            **context: Key-value pairs to add to log messages
        """
        self.logger = logger
        self.context = context
        self.old_factory = None

    def __enter__(self):
        """Enter the context - add context to logger."""
        old_factory = logging.getLogRecordFactory()

        def record_factory(*args, **kwargs):
            record = old_factory(*args, **kwargs)
            # Add context to the record
            for key, value in self.context.items():
                setattr(record, key, value)
            return record

        self.old_factory = old_factory
        logging.setLogRecordFactory(record_factory)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the context - restore original factory."""
        if self.old_factory:
            logging.setLogRecordFactory(self.old_factory)


def log_function_call(logger: logging.Logger):
    """
    Decorator to log function entry and exit.

    Useful for debugging and tracing execution flow.

    Args:
        logger: Logger instance to use

    Example:
        >>> logger = get_logger(__name__)
        >>> @log_function_call(logger)
        ... def process_resume(resume_id: str):
        ...     # Function code here
        ...     pass
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Log function entry
            logger.debug(f"Entering {func.__name__} with args={args}, kwargs={kwargs}")

            try:
                # Call the function
                result = func(*args, **kwargs)

                # Log successful exit
                logger.debug(f"Exiting {func.__name__} successfully")
                return result

            except Exception as e:
                # Log error
                logger.error(f"Error in {func.__name__}: {e}", exc_info=True)
                raise

        return wrapper
    return decorator


# Performance logging helper
class PerformanceLogger:
    """
    Context manager for logging execution time of code blocks.

    Example:
        >>> logger = get_logger(__name__)
        >>> with PerformanceLogger(logger, "AI API call"):
        ...     response = call_ai_api()
        # Logs: "AI API call completed in 2.34 seconds"
    """

    def __init__(self, logger: logging.Logger, operation: str):
        """
        Initialize the performance logger.

        Args:
            logger: Logger instance
            operation: Name of the operation being timed
        """
        self.logger = logger
        self.operation = operation
        self.start_time = None

    def __enter__(self):
        """Start timing."""
        self.start_time = datetime.now()
        self.logger.debug(f"Starting {self.operation}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop timing and log duration."""
        if self.start_time:
            duration = (datetime.now() - self.start_time).total_seconds()

            if exc_type is None:
                # Success
                self.logger.info(f"{self.operation} completed in {duration:.2f} seconds")
            else:
                # Error
                self.logger.error(
                    f"{self.operation} failed after {duration:.2f} seconds: {exc_val}"
                )


# Module-level logger for this file
_module_logger = get_logger(__name__)


def test_logging():
    """
    Test function to demonstrate all logging features.

    Run this to verify the logging system is working correctly.
    """
    logger = get_logger("test_logger")

    logger.debug("This is a DEBUG message (detailed info)")
    logger.info("This is an INFO message (normal operation)")
    logger.warning("This is a WARNING message (something to watch)")
    logger.error("This is an ERROR message (something went wrong)")
    logger.critical("This is a CRITICAL message (severe problem)")

    # Test performance logging
    with PerformanceLogger(logger, "Test operation"):
        import time
        time.sleep(1)

    # Test context logging
    with LogContext(logger, request_id="REQ123", user="john"):
        logger.info("Processing request with context")

    print("\n✓ Logging test completed! Check logs/ directory for log files.")


if __name__ == "__main__":
    # Run test when module is executed directly
    test_logging()
