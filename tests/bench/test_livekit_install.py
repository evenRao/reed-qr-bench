import hashlib
import io
import tarfile

import pytest

from reed_bench import livekit_install


@pytest.mark.parametrize("valid_checksum", [True, False])
def test_installer_stages_verified_executable_and_reuses_it(tmp_path, monkeypatch, valid_checksum):
    target = livekit_install.executable_path(tmp_path)
    contents = io.BytesIO()
    binary = b"pinned LiveKit executable"
    with tarfile.open(fileobj=contents, mode="w:gz") as package:
        member = tarfile.TarInfo(target.name)
        member.size = len(binary)
        package.addfile(member, io.BytesIO(binary))
    archive = contents.getvalue()
    checksum = hashlib.sha256(archive).hexdigest() if valid_checksum else "0" * 64
    url = "https://example.invalid/livekit.tar.gz"
    requests = []

    def download(address, timeout):
        requests.append(address)
        return io.BytesIO(checksum.encode() if address.endswith(".sha256") else archive)

    monkeypatch.setattr(livekit_install, "_asset", lambda *args: (url, None))
    monkeypatch.setattr(livekit_install.shutil, "which", lambda name: None)
    monkeypatch.setattr(livekit_install, "urlopen", download)

    if valid_checksum:
        assert livekit_install.install_livekit(tmp_path) == target
        assert target.read_bytes() == binary
        assert livekit_install.install_livekit(tmp_path) == target
    else:
        with pytest.raises(ValueError, match="checksum mismatch"):
            livekit_install.install_livekit(tmp_path)
        assert not target.exists()
    assert requests == [url + ".sha256", url]
