import pytest

from scripts.contest_bench import provision, validate_ssid


@pytest.mark.parametrize("ssid", ["a", "PulseBridge_2G", "a" * 32, "é" * 16])
def test_valid_ssid(ssid):
    validate_ssid(ssid)


@pytest.mark.parametrize("ssid", ["", "a" * 33, "é" * 17])
def test_invalid_ssid_before_provisioning(tmp_path, ssid):
    with pytest.raises(ValueError, match="1 to 32 UTF-8 bytes"):
        provision(tmp_path, "https://localhost", ssid, "fixture", "localhost")
    assert not list(tmp_path.iterdir())
