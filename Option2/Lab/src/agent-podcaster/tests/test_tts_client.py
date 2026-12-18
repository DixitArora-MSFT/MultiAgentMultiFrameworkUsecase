"""Offline checks for configurable Azure speech deployment routing."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tts_client import TTSClient


@pytest.mark.parametrize("deployment", [None, "custom-speech"])
async def test_azure_speech_uses_configured_deployment(monkeypatch, deployment):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com/")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "offline-test-key")
    monkeypatch.setenv("AZURE_OPENAI_TTS_API_VERSION", "2024-12-01-preview")
    if deployment is None:
        monkeypatch.delenv("AZURE_OPENAI_TTS_DEPLOYMENT", raising=False)
    else:
        monkeypatch.setenv("AZURE_OPENAI_TTS_DEPLOYMENT", deployment)

    with patch("tts_client.DefaultAzureCredential"):
        client = TTSClient()
    response = MagicMock(content=b"wav")
    with patch.object(client._http, "post", new=AsyncMock(return_value=response)) as post:
        try:
            assert await client._synthesize_azure_openai("Hello", "host") == b"wav"
            assert post.call_args.args[0] == (
                "https://example.openai.azure.com/openai/deployments/"
                f"{deployment or 'tts-1'}/audio/speech?api-version=2024-12-01-preview"
            )
            assert post.call_args.kwargs["headers"]["api-key"] == "offline-test-key"
        finally:
            await client.close()
