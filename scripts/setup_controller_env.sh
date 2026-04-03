#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$PROJECT_ROOT/.venv-ryu"
BUILD_DIR="$PROJECT_ROOT/.build/ryu-4.34"
SRC_DIR="$BUILD_DIR/src"
ARCHIVE_PATH="$BUILD_DIR/ryu-4.34.tar.gz"

mkdir -p "$BUILD_DIR"

python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"

pip install --upgrade pip >/dev/null
pip install 'setuptools<81' wheel pbr >/dev/null

python3 - <<'PY'
import tarfile
import urllib.request
from pathlib import Path

project_root = Path.cwd()
build_dir = project_root / ".build" / "ryu-4.34"
archive_path = build_dir / "ryu-4.34.tar.gz"
src_dir = build_dir / "src"
url = "https://files.pythonhosted.org/packages/source/r/ryu/ryu-4.34.tar.gz"

build_dir.mkdir(parents=True, exist_ok=True)
if not archive_path.exists():
    urllib.request.urlretrieve(url, archive_path)

if src_dir.exists():
    import shutil
    shutil.rmtree(src_dir)

with tarfile.open(archive_path) as tf:
    tf.extractall(build_dir)

extracted_dir = build_dir / "ryu-4.34"
extracted_dir.rename(src_dir)

hooks = src_dir / "ryu" / "hooks.py"
hooks_text = hooks.read_text()
hooks_old = """def save_orig():
    \"\"\"Save original easy_install.get_script_args.
    This is necessary because pbr's setup_hook is sometimes called
    before ours.\"\"\"
    _main_module()._orig_get_script_args = easy_install.get_script_args
"""
hooks_new = """def save_orig():
    \"\"\"Save original easy_install.get_script_args.
    This is necessary because pbr's setup_hook is sometimes called
    before ours.\"\"\"
    getter = getattr(easy_install, 'get_script_args', None)
    if getter is None and hasattr(easy_install, 'ScriptWriter'):
        def getter(dist, header=None):
            writer = easy_install.ScriptWriter.best()
            return writer.get_args(dist, header)
    _main_module()._orig_get_script_args = getter
"""
if hooks_old not in hooks_text:
    raise SystemExit("Ryu hooks.py patch target not found")
hooks.write_text(hooks_text.replace(hooks_old, hooks_new))

wsgi = src_dir / "ryu" / "app" / "wsgi.py"
wsgi_text = wsgi.read_text()
wsgi_old = """class _AlreadyHandledResponse(Response):
    # XXX: Eventlet API should not be used directly.
    from eventlet.wsgi import ALREADY_HANDLED
    _ALREADY_HANDLED = ALREADY_HANDLED

    def __call__(self, environ, start_response):
        return self._ALREADY_HANDLED
"""
wsgi_new = """class _AlreadyHandledResponse(Response):
    # XXX: Eventlet API should not be used directly.
    try:
        from eventlet.wsgi import ALREADY_HANDLED
        _ALREADY_HANDLED = ALREADY_HANDLED
    except ImportError:
        _ALREADY_HANDLED = []

    def __call__(self, environ, start_response):
        return self._ALREADY_HANDLED
"""
if wsgi_old not in wsgi_text:
    raise SystemExit("Ryu wsgi.py patch target not found")
wsgi.write_text(wsgi_text.replace(wsgi_old, wsgi_new))
PY

(
  cd "$SRC_DIR"
  pip install . --no-build-isolation >/dev/null
)

"$VENV_DIR/bin/ryu-manager" --version
printf "\nController environment is ready at %s\n" "$VENV_DIR"
