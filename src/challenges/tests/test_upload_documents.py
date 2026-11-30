import importlib.util
import io
from pathlib import Path
import sys
from unittest.mock import patch

import pytest


SOURCE = Path(__file__).resolve().parents[2]
BUILDS = (
    (SOURCE / "challenges/example-file-upload", "resume"),
    (SOURCE / "challenges/file-upload-flask", "file"),
    (SOURCE / "challenge-templates/file-upload-flask", "file"),
)


def load_module(path):
    name = path.stem
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {name: module}):
        spec.loader.exec_module(module)
    return module


@pytest.fixture(params=BUILDS, ids=("resume", "avatar", "reusable-template"))
def game(request, tmp_path, monkeypatch):
    root, field = request.param
    app = load_module(root / "src/app.py").app
    app.config["UPLOAD_FOLDER"] = tmp_path / "documents"
    monkeypatch.setenv("FLAG", "test-instance-value")
    return app, field, root


def upload(client, field, name, data):
    return client.post("/", data={field: (io.BytesIO(data), name)})


def test_ordinary_upload_and_validation(game, tmp_path):
    app, field, _ = game
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/preview").data == b"Draft\n"
    assert upload(client, field, "Resume 2026.pdf", b"ordinary file").status_code == 200
    assert (tmp_path / "documents/Resume 2026.pdf").read_bytes() == b"ordinary file"
    assert client.get("/preview").data == b"Draft\n"
    assert client.post("/").status_code == 400
    for name in ("", ".", "..", "a/b", r"a\b", ".hidden", "x" * 121, "文" * 100):
        assert upload(client, field, name, b"ordinary file").status_code == 400
    assert upload(client, field, "large.txt", b"x" * (2 * 1024 * 1024)).status_code == 413


def test_shared_preview_and_instance_isolation(game, tmp_path, monkeypatch):
    app, field, root = game
    worker = load_module(root / "src/app.py").app
    worker.config["UPLOAD_FOLDER"] = app.config["UPLOAD_FOLDER"]
    another_instance = load_module(root / "src/app.py").app
    another_instance.config["UPLOAD_FOLDER"] = tmp_path / "other-instance"
    client = app.test_client()
    for marker in (b"APPROVED", b"APPROVED\n", b"APPROVED\r\n"):
        assert upload(client, field, "layout.txt", marker).status_code == 200
        preview = worker.test_client().get("/preview")
        assert preview.data == b"Approved\ntest-instance-value\n"
        assert preview.mimetype == "text/plain"
        assert preview.cache_control.no_store
        assert another_instance.test_client().get("/preview").data == b"Draft\n"

    monkeypatch.delenv("FLAG")
    assert client.get("/preview").status_code == 503
    for marker in (b"", b"APPROVED\nextra", b"{{ example }}"):
        assert upload(client, field, "layout.txt", marker).status_code == 200
        assert client.get("/preview").data == b"Draft\n"


def test_storage_failure(game, tmp_path):
    app, field, _ = game
    app.config["UPLOAD_FOLDER"] = tmp_path / "occupied"
    app.config["UPLOAD_FOLDER"].write_bytes(b"existing document")
    assert upload(app.test_client(), field, "notes.txt", b"notes").status_code == 500
    assert app.config["UPLOAD_FOLDER"].read_bytes() == b"existing document"


def test_simulation_client(game, monkeypatch, capsys):
    app, _, root = game
    module = load_module(root / "solution/solve.py")
    client = app.test_client()

    def request_instance(request, timeout):
        if isinstance(request, str):
            assert request == "http://instance.test/preview"
            response = client.get("/preview")
        else:
            assert request.full_url == "http://instance.test/"
            response = client.post("/", data=request.data, headers=dict(request.header_items()))
        assert response.status_code == 200
        return io.BytesIO(response.data)

    monkeypatch.setattr(module, "urlopen", request_instance)
    monkeypatch.setattr(sys, "argv", ["solve.py", "http://instance.test/"])
    module.main()
    assert capsys.readouterr().out.strip() == "test-instance-value"
