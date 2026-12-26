import pytest


def pytest_collection_modifyitems(items):
    """The acceptance tests are slow and need a real command: they run elsewhere."""
    for item in items:
        if "acceptance" in item.nodeid:
            item.add_marker(pytest.mark.skip(reason="run elsewhere"))
