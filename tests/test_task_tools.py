import pytest

from app.tools.registry import dispatch
from app.tools.task_tools import ToolError, get_task_by_id, get_tasks


def test_get_tasks_returns_all_by_default():
    assert {t["id"] for t in get_tasks()} == {101, 102, 103, 104, 105}


@pytest.mark.parametrize("status", [None, "all", "", "  ALL "])
def test_get_tasks_all_aliases(status):
    assert len(get_tasks(status)) == 5


def test_get_tasks_filters_by_status():
    open_tasks = get_tasks("open")
    assert {t["id"] for t in open_tasks} == {101, 103, 104}
    assert all(t["status"] == "open" for t in open_tasks)


def test_get_tasks_rejects_invalid_status():
    with pytest.raises(ToolError, match="invalid status"):
        get_tasks("closed")


def test_get_tasks_rejects_non_string_status():
    with pytest.raises(ToolError):
        get_tasks(123)  # type: ignore[arg-type]


def test_get_task_by_id_found():
    assert get_task_by_id(101)["title"] == "Fix login timeout on mobile Safari"


def test_get_task_by_id_accepts_digit_string():
    assert get_task_by_id("102")["id"] == 102


def test_get_task_by_id_unknown():
    with pytest.raises(ToolError, match="not found"):
        get_task_by_id(999)


@pytest.mark.parametrize("bad", [0, -1, "abc", 1.5, True, None])
def test_get_task_by_id_malformed(bad):
    with pytest.raises(ToolError):
        get_task_by_id(bad)


# --- dispatcher ---

def test_dispatch_success():
    result = dispatch("get_task_by_id", {"task_id": 103})
    assert result["ok"] is True
    assert result["result"]["id"] == 103


def test_dispatch_unknown_tool():
    result = dispatch("delete_everything", {})
    assert result == {"ok": False, "error": "unknown tool 'delete_everything'"}


def test_dispatch_rejects_unexpected_arguments():
    result = dispatch("get_tasks", {"status": "open", "path": "/etc/passwd"})
    assert result["ok"] is False
    assert "unexpected arguments" in result["error"]


def test_dispatch_missing_required_argument():
    result = dispatch("get_task_by_id", {})
    assert result["ok"] is False


def test_dispatch_non_dict_arguments():
    assert dispatch("get_tasks", ["open"])["ok"] is False


def test_dispatch_tool_error_is_returned_not_raised():
    result = dispatch("get_task_by_id", {"task_id": 999})
    assert result == {"ok": False, "error": "task 999 not found"}
