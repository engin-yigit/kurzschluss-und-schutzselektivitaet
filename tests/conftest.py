import pytest

from kurzschluss.model import reference, settings


@pytest.fixture(scope="session")
def cfg():
    return settings()


@pytest.fixture(scope="session")
def template(cfg):
    return reference(cfg)
