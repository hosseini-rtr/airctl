from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv

from src.actions import get_backend
from src.config.settings import load_settings
from src.engine import run as run_engine
from src.rl import BanditAgent
from src.tracker.model_manager import ModelManager
from src.tracker.paths import MODEL_PATH

load_dotenv()

app = typer.Typer(help="Control your system with hand gestures and a webcam.")
actions_app = typer.Typer(help="Inspect and test actions.")
app.add_typer(actions_app, name="actions")
rl_app = typer.Typer(help="Inspect or reset the learned gesture-to-action table.")
app.add_typer(rl_app, name="rl")


@app.command()
def run(
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="TOML config file."),
    camera_index: Optional[int] = typer.Option(None, "--camera", help="Webcam index."),
    preview: bool = typer.Option(False, "--preview", help="Show a debug window."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print gestures without firing actions."),
    learn: bool = typer.Option(False, "--learn", help="Enable reinforcement learning of bindings."),
    pointer: bool = typer.Option(False, "--pointer", help="Index finger moves the mouse, pinch clicks."),
):
    """Start the gesture loop (camera -> gestures -> actions)."""
    settings = load_settings(config)
    if camera_index is not None:
        settings.camera_index = camera_index
    if learn:
        settings.rl.enabled = True
    if pointer:
        settings.pointer.enabled = True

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


@rl_app.command("show")
def rl_show(config: Optional[Path] = typer.Option(None, "--config", "-c")):
    """Print the learned value for each gesture and action."""
    settings = load_settings(config)
    backend = get_backend()
    agent = BanditAgent(
        Path(settings.rl.path).expanduser(),
        candidates=settings.rl.candidates or backend.actions(),
        priors=settings.bindings,
    )
    if not agent.q:
        print("No learned values yet.")
        return
    for gesture in sorted(agent.q):
        best, value = max(agent.q[gesture].items(), key=lambda kv: kv[1])
        print(f"{gesture}: best={best} ({value:+.2f})")
        for action, v in sorted(agent.q[gesture].items(), key=lambda kv: -kv[1]):
            print(f"    {action:20} {v:+.2f}")


@rl_app.command("reset")
def rl_reset(config: Optional[Path] = typer.Option(None, "--config", "-c")):
    """Forget all learned values and go back to the configured bindings."""
    settings = load_settings(config)
    BanditAgent(Path(settings.rl.path).expanduser(), candidates=[], priors={}).reset()
    print("RL table reset.")


if __name__ == "__main__":
    app()
