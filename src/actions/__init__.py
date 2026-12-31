import platform

from .macos import MacOSBackend


def get_backend():
    system = platform.system()
    if system == "Darwin":
        return MacOSBackend()
    raise RuntimeError(
        f"airctl currently supports macOS only (detected {system}). "
        "Windows and Linux backends are planned."
    )
