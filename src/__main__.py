from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv

from src.actions import get_backend
from src.config.settings import load_settings
from src.engine import run as run_engine
from src.tracker.model_manager import ModelManager
from src.tracker.paths import MODEL_PATH

load_dotenv()

app = typer.Typer(help="Control your system with hand gestures and a webcam.")
actions_app = typer.Typer(help="Inspect and test actions.")
app.add_typer(actions_app, name="actions")


@app.command()
def run(
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="TOML config file."),
    camera_index: Optional[int] = typer.Option(None, "--camera", help="Webcam index."),
    preview: bool = typer.Option(False, "--preview", help="Show a debug window."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print gestures without firing actions."),
):
    """Start the gesture loop (camera -> gestures -> actions)."""
    settings = load_settings(config)
    if camera_index is not None:
        settings.camera_index = camera_index

    backend = get_backend()
    ModelManager.ensure_model()
    run_engine(settings, backend, preview=preview, dry_run=dry_run)


@app.command()
def status():
    """Show basic runtime status."""
    try:
        backend = get_backend().name
    except RuntimeError as e:
        backend = f"unsupported ({e})"
    print(f"backend: {backend}")
    print(f"model:   {MODEL_PATH} ({'present' if MODEL_PATH.exists() else 'missing'})")


@actions_app.command("list")
def actions_list():
    """List actions supported by the current platform backend."""
    for name in get_backend().actions():
        print(name)


@actions_app.command("test")
def actions_test(name: str):
    """Trigger an action without gestures (for debugging)."""
    backend = get_backend()
    if name not in backend.actions():
        raise typer.BadParameter(f"Unknown action. Choose from: {', '.join(backend.actions())}")
    backend.run(name)
    print(f"ran {name}")


if __name__ == "__main__":
    app()
