from aidirector.config import ModelEndpointConfig
from aidirector.ai.providers._http import is_local_ollama


def test_loopback_ollama_is_gpu_resident():
    cfg = ModelEndpointConfig(
        provider="openai-compatible",
        model="qwen3.5:4b",
        base_url="http://127.0.0.1:11434/v1",
    )
    assert is_local_ollama(cfg)


def test_localhost_ollama_is_gpu_resident():
    cfg = ModelEndpointConfig(
        provider="openai-compatible",
        model="qwen3.5:9b",
        base_url="http://localhost:11434/v1",
    )
    assert is_local_ollama(cfg)


def test_remote_openai_compatible_provider_is_not_gpu_resident():
    cfg = ModelEndpointConfig(
        provider="openai-compatible",
        model="example-model",
        base_url="https://api.example.invalid/v1",
    )
    assert not is_local_ollama(cfg)


def test_other_local_server_is_not_assumed_to_be_ollama():
    cfg = ModelEndpointConfig(
        provider="openai-compatible",
        model="example-model",
        base_url="http://127.0.0.1:8000/v1",
    )
    assert not is_local_ollama(cfg)
