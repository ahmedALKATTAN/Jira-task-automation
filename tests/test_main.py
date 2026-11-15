from ai_smart_task.main import greet


def test_greet():
    assert greet("Ahmed") == "Hello, Ahmed!"
