import io
import struct
import wave

import numpy as np
import pytest

from dsp.audio import RATE, analyze, encode, finite_samples, ppg_rate, read_pcm, resample
from simulator.device import capture, endpoint, synthesize


@pytest.mark.parametrize("mode",["heart","lung"])
@pytest.mark.parametrize("duration",[20,30,60])
def test_format_and_quality(mode,duration):
    data = synthesize(mode,duration)
    source = read_pcm(data,duration)
    result, processed = analyze(source,mode)
    assert len(read_pcm(processed)) == len(source)
    assert result["quality"]["usable"] and 0 <= result["quality"]["score"] <= 100
    assert len(result["waveform"]) == 480 and len(result["spectrogram"]) == 160


@pytest.mark.parametrize("fault",["noise","silence","clipping"])
def test_abstention(fault):
    x = read_pcm(synthesize("heart",20,fault=fault))
    quality = analyze(x,"heart")[0]["quality"]
    assert not quality["usable"] and fault in quality["flags"]


@pytest.mark.parametrize("value",[[],[float("nan")],[float("inf")],[[.1,.2]],[2.]])
def test_validate_signal(value):
    with pytest.raises(ValueError):
        finite_samples(value)


@pytest.mark.parametrize("fault",["corrupt","incomplete"])
def test_invalid_pcm(fault):
    with pytest.raises(ValueError):
        read_pcm(synthesize("heart",20,fault=fault))


def test_duration_channels_and_rate():
    buf = io.BytesIO()
    with wave.open(buf,"wb") as writer:
        writer.setparams((2,2,RATE,0,"NONE",""))
        writer.writeframes(b"\0"*256)
    with pytest.raises(ValueError):
        read_pcm(buf.getvalue())
    with pytest.raises(ValueError):
        read_pcm(encode(np.zeros(800),8000))
    with pytest.raises(ValueError):
        read_pcm(synthesize("heart",20),30)
    with pytest.raises(ValueError):
        analyze([.1],"heart")


def test_resampling_and_pulse():
    x = np.sin(2*np.pi*np.arange(2400)/100*.95)
    assert ppg_rate(x,100)==pytest.approx(57,abs=1)
    assert ppg_rate(np.zeros(1000),100) is None
    assert len(resample(x,8000))==len(x)*2
    with pytest.raises(ValueError):
        resample(x,-1)


@pytest.mark.parametrize("fault",["disconnected","full"])
def test_no_incomplete_queue(tmp_path,fault):
    from uuid import uuid4
    with pytest.raises(OSError):
        capture(tmp_path,str(uuid4()),"heart",20,device=str(uuid4()),fault=fault)
    assert not list(tmp_path.rglob("pending.json"))


def test_verified_transport():
    assert endpoint("https://example.org/")=="https://example.org"
    with pytest.raises(ValueError):
        endpoint("http://example.org")
