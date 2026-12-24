import pytest

from api.config import Settings


def test_static_auth_forbidden_in_production():
    with pytest.raises(ValueError):
        Settings(app_env="production", auth_mode="static", static_tokens_file="x").validate()


def test_google_auth_requires_audience():
    with pytest.raises(ValueError):
        Settings(auth_mode="google").validate()
    Settings(auth_mode="google", google_audience="client-id.apps.googleusercontent.com").validate()
