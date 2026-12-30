"""Animation timing helpers that preserve fractional frames per second."""


def frame_interval_ms(fps: float) -> int:
    """Convert FPS to Qt's integer millisecond timer interval."""
    value = float(fps)
    if value <= 0:
        raise ValueError("fps must be positive")
    return max(1, round(1000.0 / value))
