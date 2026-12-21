import asyncio
import json
import os
import stat
import pytest
from app.core import config

@pytest.fixture
def vault(monkeypatch, tmp_path):
    monkeypatch.setattr(config, 'CREDENTIAL_FILE', tmp_path/'private'/'credentials.json')
    monkeypatch.setattr(config, 'BASE_DIR', tmp_path/'backend')
    monkeypatch.setenv('COMPANION_TEST_MODE', '1')
    for key in config.CREDENTIAL_KEYS:
        monkeypatch.setenv(key, "")
    return config.CREDENTIAL_FILE


def test_saved_key_survives_reload_and_placeholder_env(vault, monkeypatch):
    config.save_env_key('GEMINI_API_KEY','real-fixture-secret-123')
    monkeypatch.setenv('GEMINI_API_KEY','AIzaTestMockKey')
    assert config.get_provider_key('GEMINI_API_KEY')=='real-fixture-secret-123'
    assert stat.S_IMODE(vault.stat().st_mode)==0o600


def test_bad_or_empty_save_does_not_replace(vault):
    config.save_env_key('GEMINI_API_KEY','real-fixture-secret-123')
    before=vault.read_bytes()
    config.save_env_key('GEMINI_API_KEY','')
    with pytest.raises(ValueError):config.save_env_key('GEMINI_API_KEY','AIzaTestMockKey')
    assert vault.read_bytes()==before


def test_failed_write_preserves_file_and_memory(vault,monkeypatch):
    config.save_env_key('GEMINI_API_KEY','real-fixture-secret-123')
    before=vault.read_bytes()
    def fail(*args):raise OSError('disk full')
    monkeypatch.setattr(config.os,'replace',fail)
    with pytest.raises(OSError):config.save_env_key('GEMINI_API_KEY','replacement-real-secret')
    assert vault.read_bytes()==before
    assert os.environ['GEMINI_API_KEY']=='real-fixture-secret-123'


def test_legacy_migration_skips_backend_placeholder(vault, monkeypatch):
    monkeypatch.setenv('COMPANION_TEST_MODE','0')
    config.BASE_DIR.mkdir()
    (config.BASE_DIR.parent/'.env').write_text('GEMINI_API_KEY="legacy-real-secret"\n')
    (config.BASE_DIR/'.env').write_text('GEMINI_API_KEY="AIzaTestMockKey"\n')
    assert config.get_provider_key('GEMINI_API_KEY')=='legacy-real-secret'
    (config.BASE_DIR.parent/'.env').unlink()
    monkeypatch.delenv('GEMINI_API_KEY')
    assert config.get_provider_key('GEMINI_API_KEY')=='legacy-real-secret'


def test_corrupt_store_is_not_silently_overwritten(vault):
    vault.parent.mkdir();vault.write_text('{broken')
    with pytest.raises(RuntimeError):config.save_env_key('GEMINI_API_KEY','real-fixture-secret')
    assert vault.read_text()=='{broken'


def test_cloudflare_account_is_saved_for_the_studio(vault, monkeypatch):
    config.save_env_key('CLOUDFLARE_ACCOUNT_ID', 'a1b2c3d4e5f6789012345678abcdef01')
    config.save_env_key('CLOUDFLARE_API_TOKEN', 'cfut-workers-ai-token-9f3a')
    assert config.get_provider_key('CLOUDFLARE_ACCOUNT_ID') == 'a1b2c3d4e5f6789012345678abcdef01'
    assert config.get_provider_key('CLOUDFLARE_API_TOKEN') == 'cfut-workers-ai-token-9f3a'
    with pytest.raises(ValueError):
        config.save_env_key('CLOUDFLARE_API_TOKEN', 'your_cloudflare_token')
    assert config.get_provider_key('CLOUDFLARE_API_TOKEN') == 'cfut-workers-ai-token-9f3a'

    from fastapi import HTTPException
    from app.api import media
    monkeypatch.setattr(media.media_search_service, 'get_providers_status', lambda: {})
    saved = asyncio.run(media.save_provider_keys(media.ProviderKeysRequest(
        cloudflare_account_id='a1b2c3d4e5f6789012345678abcdef01',
        cloudflare_api_token='cfut-workers-ai-token-9f3a',
    )))
    assert saved['success'] is True
    status = asyncio.run(media.get_provider_configuration())
    assert status['cloudflare_saved'] is True
    assert status['cloudflare_api_token'] == 'cfut-workers-ai-token-9f3a'
    assert 'cfut' not in str(saved)
    with pytest.raises(HTTPException) as caught:
        asyncio.run(media.save_provider_keys(media.ProviderKeysRequest(cloudflare_api_token='your_cloudflare_token')))
    assert caught.value.status_code == 400


def test_krea_key_is_saved_for_the_studio(vault, monkeypatch):
    from fastapi import HTTPException
    from app.api import media
    monkeypatch.setattr(media.media_search_service, 'get_providers_status', lambda: {})
    saved = asyncio.run(media.save_provider_keys(media.ProviderKeysRequest(krea_api_key='krea-studio-token-9f3ab2')))
    assert saved['success'] is True
    status = asyncio.run(media.get_provider_configuration())
    assert status['krea_saved'] is True
    assert status['krea_api_key'] == 'krea-studio-token-9f3ab2'
    assert 'krea-studio' not in str(saved)
    assert config.get_provider_key('KREA_API_KEY') == 'krea-studio-token-9f3ab2'
    with pytest.raises(HTTPException) as caught:
        asyncio.run(media.save_provider_keys(media.ProviderKeysRequest(krea_api_key='your_krea_key')))
    assert caught.value.status_code == 400


def test_opening_keys_shows_the_saved_values(vault):
    config.save_gemini_keys(['first-real-secret', 'second-real-secret'])
    config.save_env_key('PEXELS_API_KEY', 'pexels-real-secret')
    config.save_env_key('CLOUDFLARE_ACCOUNT_ID', 'a1b2c3d4e5f6789012345678abcdef01')
    config.save_env_key('CLOUDFLARE_API_TOKEN', 'cfut-workers-ai-token-9f3a')
    config.save_env_key('KREA_API_KEY', 'krea-studio-token-9f3ab2')
    from app.api import media
    status = asyncio.run(media.get_provider_configuration())
    assert status['gemini_api_key'] == 'first-real-secret\nsecond-real-secret'
    assert status['pexels_api_key'] == 'pexels-real-secret'
    assert status['pixabay_api_key'] == ''
    assert status['cloudflare_account_id'] == 'a1b2c3d4e5f6789012345678abcdef01'
    assert status['cloudflare_api_token'] == 'cfut-workers-ai-token-9f3a'
    assert status['krea_api_key'] == 'krea-studio-token-9f3ab2'
    assert status['gemini_saved'] is True
    assert status['krea_saved'] is True


def test_picture_keys_are_tried_in_order(vault):
    config.save_gemini_keys(['first-real-secret', 'second-real-secret', 'first-real-secret'])
    config.save_env_key('GOOGLE_API_KEY', 'alias-real-secret')
    assert config.provider_keys() == ['first-real-secret', 'alias-real-secret', 'second-real-secret']


def test_a_saved_gemini_key_does_not_hide_the_env_key(vault):
    config.save_env_key('GEMINI_API_KEY', 'saved-invalid-secret')
    config.BASE_DIR.mkdir()
    (config.BASE_DIR / '.env').write_text('GEMINI_API_KEY=env-working-secret\n', encoding='utf-8')
    assert config.provider_keys() == ['saved-invalid-secret', 'env-working-secret']


def test_google_alias_and_provider_share_lookup(vault):
    from app.services.media_providers.google_ai import GoogleAIProvider
    config.save_env_key('GOOGLE_API_KEY','alias-real-secret')
    assert GoogleAIProvider().get_api_key()==config.get_provider_key('GEMINI_API_KEY')=='alias-real-secret'


def test_fresh_process_reads_saved_key_without_dotenv(vault):
    import subprocess
    import sys
    from pathlib import Path
    config.save_env_key('GEMINI_API_KEY', 'restart-fixture-secret')
    env = dict(os.environ, COMPANION_CREDENTIAL_FILE=str(vault), COMPANION_TEST_MODE='1')
    env.pop('GEMINI_API_KEY', None)
    env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1])
    result = subprocess.run([sys.executable, '-c',
        "from app.core.config import get_provider_key; print(bool(get_provider_key('GEMINI_API_KEY')))"],
        env=env, capture_output=True, text=True, check=True)
    assert result.stdout.strip() == 'True'
