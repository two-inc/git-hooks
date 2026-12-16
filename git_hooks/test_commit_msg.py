import pytest
from unittest import mock
from commit_msg import get_exit_code
from commit_msg import main


@pytest.mark.parametrize(
    "commit_msg, exit_code",
    [
        ("T-5482/feat: Amazing new feature", 0),
        ("feat: Amazing new feature", 1),
        ("X-5482/feat: Amazing new feature", 0),
        ("X-5482/Amazing new feature", 1),
    ],
)
def test_get_exit_code(commit_msg, exit_code):
    assert get_exit_code(commit_msg) == exit_code


@mock.patch("sys.argv", ["commit_msg.py", "COMMIT_MSG"])
def test_main():
    with mock.patch(
        "builtins.open", mock.mock_open(read_data="T-5482/feat: Amazing new feature")
    ):
        # check exit code
        with mock.patch("sys.exit") as mock_exit:
            main()
            mock_exit.assert_called_once_with(0)


@pytest.mark.parametrize(
    "commit_msg, exit_code",
    [
        ("T-5482/feat!: Breaking change", 0),
        ("t-5482/fix: Lowercase issue reference", 0),
        ("Merge branch 'main' into feature", 0),
        ('Revert "T-5482/feat: Amazing new feature"', 0),
        ("Bump version 26.03.10 -> 26.10.06", 0),
        ("T-5482/feature: Unknown commit type", 1),
        ("T-5482/feat:Missing space after colon", 1),
        ("T-5482 feat: Missing slash", 1),
        ("T5482/feat: Missing hyphen in issue", 1),
        ("T-/feat: Missing issue number", 1),
        ("T-123456/feat: Issue number too long", 1),
        ("ABCDE-1/feat: Team key too long", 1),
        ("Amazing new feature T-5482/feat: ", 1),
        ("", 1),
    ],
)
def test_get_exit_code_edge_cases(commit_msg, exit_code):
    assert get_exit_code(commit_msg) == exit_code


@pytest.mark.parametrize(
    "commit_msg, exit_code",
    [
        ("T-5482/feat: Amazing new feature", 0),
        ("Amazing new feature", 1),
    ],
)
def test_main_reports_result(tmp_path, capsys, commit_msg, exit_code):
    commit_msg_file = tmp_path / "COMMIT_EDITMSG"
    commit_msg_file.write_text(commit_msg)
    with mock.patch("sys.argv", ["commit_msg.py", str(commit_msg_file)]):
        with pytest.raises(SystemExit) as exc_info:
            main()
    assert exc_info.value.code == exit_code
    stderr = capsys.readouterr().err
    if exit_code == 0:
        assert "Commit message contains reference to Linear issue" in stderr
    else:
        assert "needs to be prefixed with a reference to a Linear issue" in stderr
