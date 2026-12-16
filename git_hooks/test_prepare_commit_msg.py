from unittest import mock
import pytest
import subprocess
import common
from prepare_commit_msg import extract_branch_data
from prepare_commit_msg import extract_commit_msg_title_data
from prepare_commit_msg import get_branch_name
from prepare_commit_msg import retrieve_linear_issue
from prepare_commit_msg import prepare_commit_msg
from prepare_commit_msg import prefix_to_commit_type
from prepare_commit_msg import main
from prepare_commit_msg import linear_client
from prepare_commit_msg import retrieve_linear_data

from prepare_commit_msg import EDITOR_TEXT


@mock.patch("prepare_commit_msg.linear_client")
@mock.patch("prepare_commit_msg.get_branch_name")
@mock.patch("sys.argv", ["prepare_commit_msg.py", "COMMIT_MSG"])
@mock.patch("prepare_commit_msg.LINEAR_API_KEY", "API_KEY")
@pytest.mark.parametrize(
    "read_data, branch, linear_called",
    [
        ("T-5482/feat: Amazing new feature", "t-1234-issue-title", False),
        ("feat: Amazing new feature", "issue-title", False),
        (f"\n{EDITOR_TEXT}", "test/t-1234-issue-title", True),
    ],
)
@pytest.mark.parametrize("exception", [None, Exception])
def test_main(
    mock_get_branch_name,
    mock_linear_client,
    read_data,
    branch,
    linear_called,
    exception,
):
    mock_get_branch_name.return_value = branch
    mock_client = mock.Mock()
    mock_client.execute.return_value = {
        "issue": {"title": "Title", "description": "Description"}
    }
    mock_client.execute.side_effect = exception
    mock_linear_client.return_value = mock_client
    with mock.patch("builtins.open", mock.mock_open(read_data=read_data)):
        # check exit code
        main()
    mock_get_branch_name.assert_called_once()
    if linear_called:
        mock_client.execute.assert_called_once()
    else:
        mock_client.execute.assert_not_called()


@pytest.mark.parametrize("expected", ["feat/branch", "branch", None])
def test_get_branch_name(expected):
    with mock.patch(
        "subprocess.check_output",
        return_value=expected.encode() if expected else expected,
        side_effect=None if expected else subprocess.CalledProcessError(1, "git"),
    ):
        assert get_branch_name() == expected


@mock.patch("prepare_commit_msg.linear_client")
def test_retrieve_linear_issue(mock_linear_client):
    mock_client = mock.Mock()
    mock_linear_client.return_value = mock_client
    mock_client.execute.return_value = {
        "issue": {"title": "Title", "description": "Description"}
    }
    assert retrieve_linear_issue("T-5482") == {
        "title": "Title",
        "description": "Description\n\n",
    }
    (request,), kwargs = mock_client.execute.call_args
    assert request.variable_values == {"issue": "T-5482"}
    assert kwargs == {}


@pytest.mark.parametrize(
    "branch, expected",
    [
        (
            "feat/cet-123-branch-title",
            {
                "issue": "CET-123",
                "commit_type": "feat",
                "commit_msg_title": "Branch title",
            },
        ),
        (
            "cet-123-branch-title",
            {
                "issue": "CET-123",
                "commit_type": "",
                "commit_msg_title": "Branch title",
            },
        ),
        (
            "branch-title",
            {
                "issue": "",
                "commit_type": "",
                "commit_msg_title": "Branch title",
            },
        ),
        (
            "dae-75-design-spec-for-configurable-oidc-provider-for-merchants",
            {
                "issue": "DAE-75",
                "commit_type": "",
                "commit_msg_title": "Design spec for configurable oidc provider for merchants",
            },
        ),
        (
            "feat/dae-75-design-spec-for-configurable-oidc-provider-for-merchants",
            {
                "issue": "DAE-75",
                "commit_type": "feat",
                "commit_msg_title": "Design spec for configurable oidc provider for merchants",
            },
        ),
        (
            "fix/abc-123-very-long-branch-name-with-many-hyphens-and-words",
            {
                "issue": "ABC-123",
                "commit_type": "fix",
                "commit_msg_title": "Very long branch name with many hyphens and words",
            },
        ),
        (
            "hotfix/xyz-456-update-critical-security-vulnerability-in-auth-module",
            {
                "issue": "XYZ-456",
                "commit_type": "hotfix",
                "commit_msg_title": "Update critical security vulnerability in auth module",
            },
        ),
    ],
)
def test_extract_branch_data(branch, expected):
    assert extract_branch_data(branch) == expected


@pytest.mark.parametrize(
    "commit_msg_title, expected",
    [
        (
            "cet-123/feat: commit title",
            {
                "issue": "CET-123",
                "commit_type": "feat",
                "commit_msg_title": "commit title",
            },
        ),
        (
            "CET-123/Commit title",
            {
                "issue": "CET-123",
                "commit_type": "",
                "commit_msg_title": "Commit title",
            },
        ),
        (
            "feat: Commit title",
            {
                "issue": "",
                "commit_type": "feat",
                "commit_msg_title": "Commit title",
            },
        ),
        (
            "Commit title",
            {
                "issue": "",
                "commit_type": "",
                "commit_msg_title": "Commit title",
            },
        ),
    ],
)
def test_extract_commit_msg_title_data(commit_msg_title, expected):
    assert extract_commit_msg_title_data(commit_msg_title) == expected


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", None)
@pytest.mark.parametrize(
    "raw_commit_msg, branch, expected_commit_msg",
    [
        (
            "",
            "dae-75-design-spec-for-configurable-oidc-provider-for-merchants",
            "DAE-75/feat: Design spec for configurable oidc provider for merchants",
        ),
        (
            "",
            "feat/dae-75-design-spec-for-configurable-oidc-provider-for-merchants",
            "DAE-75/feat: Design spec for configurable oidc provider for merchants",
        ),
        (
            "",
            "fix/abc-123-very-long-branch-name-with-many-hyphens-and-words",
            "ABC-123/fix: Very long branch name with many hyphens and words",
        ),
        (
            "",
            "branch-without-issue",
            "feat: Branch without issue",
        ),
    ],
)
def test_prepare_commit_msg_with_default_commit_type(
    raw_commit_msg, branch, expected_commit_msg
):
    result = prepare_commit_msg(raw_commit_msg, branch)
    assert result == expected_commit_msg


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", None)
@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "fix")
@pytest.mark.parametrize(
    "raw_commit_msg, branch, expected_commit_msg",
    [
        (
            "",
            "dae-75-design-spec-for-configurable-oidc-provider-for-merchants",
            "DAE-75/fix: Design spec for configurable oidc provider for merchants",
        ),
        (
            "",
            "abc-123-branch-without-prefix",
            "ABC-123/fix: Branch without prefix",
        ),
        (
            "",
            "branch-without-issue",
            "fix: Branch without issue",
        ),
    ],
)
def test_prepare_commit_msg_with_custom_default_commit_type(
    raw_commit_msg, branch, expected_commit_msg
):
    result = prepare_commit_msg(raw_commit_msg, branch)
    assert result == expected_commit_msg


@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "feat")
@pytest.mark.parametrize(
    "prefix, expected",
    [
        ("feat", "feat"),
        ("fix", "fix"),
        ("chore", "chore"),
        ("unknown", "feat"),  # Should fall back to DEFAULT_COMMIT_TYPE
        ("invalid", "feat"),  # Should fall back to DEFAULT_COMMIT_TYPE
    ],
)
def test_prefix_to_commit_type_with_default_feat(prefix, expected):
    result = prefix_to_commit_type(prefix)
    assert result == expected


@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "chore")
@pytest.mark.parametrize(
    "prefix, expected",
    [
        ("feat", "feat"),
        ("fix", "fix"),
        ("chore", "chore"),
        ("unknown", "chore"),  # Should fall back to DEFAULT_COMMIT_TYPE
        ("invalid", "chore"),  # Should fall back to DEFAULT_COMMIT_TYPE
    ],
)
def test_prefix_to_commit_type_with_default_chore(prefix, expected):
    result = prefix_to_commit_type(prefix)
    assert result == expected


@pytest.mark.parametrize(
    "prefix, expected",
    [
        pytest.param(
            "ciaran",
            "feat",
            marks=pytest.mark.xfail(
                reason="prefix_regex has no end anchor, so a username starting with a commit type is read as that type",
                strict=True,
            ),
        ),
        pytest.param(
            "tester",
            "feat",
            marks=pytest.mark.xfail(
                reason="prefix_regex has no end anchor, so a username starting with a commit type is read as that type",
                strict=True,
            ),
        ),
    ],
)
@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "feat")
def test_prefix_to_commit_type_requires_whole_prefix(prefix, expected):
    assert prefix_to_commit_type(prefix) == expected


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", "lin_api_key")
def test_linear_client_uses_api_key():
    client = linear_client()
    assert client.transport.url == "https://api.linear.app/graphql"
    assert client.transport.headers == {"Authorization": "lin_api_key"}


@mock.patch("prepare_commit_msg.linear_client")
@pytest.mark.parametrize(
    "issue, expected",
    [
        ({"title": None, "description": None}, {"title": "", "description": ""}),
        (
            {"title": "  Padded title \n", "description": "\n Body text \n"},
            {"title": "Padded title", "description": "Body text\n\n"},
        ),
    ],
)
def test_retrieve_linear_issue_normalises_fields(mock_linear_client, issue, expected):
    mock_linear_client.return_value.execute.return_value = {"issue": issue}
    assert retrieve_linear_issue("T-5482") == expected


class LinearQueryError(Exception):
    def __init__(self, errors):
        super().__init__("query failed")
        self.errors = errors


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", "API_KEY")
@mock.patch("prepare_commit_msg.retrieve_linear_issue")
def test_retrieve_linear_data_success(mock_retrieve_linear_issue):
    mock_retrieve_linear_issue.return_value = {
        "title": "Issue title",
        "description": "Issue description\n\n",
    }
    for edit_mode in (True, False):
        assert retrieve_linear_data("T-5482", edit_mode) == {
            "commit_msg_title": "Issue title",
            "commit_msg_body": "Issue description\n\n",
        }
    mock_retrieve_linear_issue.assert_called_with("T-5482")


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", "API_KEY")
@mock.patch("prepare_commit_msg.retrieve_linear_issue")
@pytest.mark.parametrize(
    "exception, expected_lines",
    [
        (
            LinearQueryError(
                [{"message": "Entity not found"}, {"message": "Access denied"}]
            ),
            ["#\tEntity not found", "#\tAccess denied"],
        ),
        (ConnectionError("Connection refused"), ["#\tConnection refused"]),
    ],
)
def test_retrieve_linear_data_error(
    mock_retrieve_linear_issue, exception, expected_lines
):
    mock_retrieve_linear_issue.side_effect = exception
    assert retrieve_linear_data("T-5482", edit_mode=False) == {}
    result = retrieve_linear_data("T-5482", edit_mode=True)
    assert set(result) == {"commit_msg_body"}
    assert result["commit_msg_body"].splitlines() == [
        "# Error fetching issue details from Linear:",
        "#",
        *expected_lines,
        "#",
    ]


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", None)
@mock.patch("prepare_commit_msg.retrieve_linear_issue")
def test_retrieve_linear_data_without_api_key(mock_retrieve_linear_issue):
    assert retrieve_linear_data("T-5482", edit_mode=False) == {}
    result = retrieve_linear_data("T-5482", edit_mode=True)
    assert set(result) == {"commit_msg_body"}
    lines = result["commit_msg_body"].splitlines()
    assert lines[0].startswith("# NEW FEATURE")
    assert all(line.startswith("#") for line in lines)
    assert "LINEAR_API_KEY" in result["commit_msg_body"]
    mock_retrieve_linear_issue.assert_not_called()


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", "API_KEY")
@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "feat")
@mock.patch("prepare_commit_msg.retrieve_linear_issue")
@pytest.mark.parametrize(
    "linear_issue, expected_commit_msg",
    [
        (
            {"title": "Fix login redirect", "description": "Steps to reproduce\n\n"},
            "T-1234/fix: Fix login redirect\n\nSteps to reproduce\n\n",
        ),
        (
            {"title": "chore: Rotate keys", "description": ""},
            "T-1234/chore: Rotate keys",
        ),
        (
            {"title": "", "description": ""},
            "T-1234/fix: Issue title",
        ),
    ],
)
def test_prepare_commit_msg_uses_linear_issue(
    mock_retrieve_linear_issue, linear_issue, expected_commit_msg
):
    mock_retrieve_linear_issue.return_value = linear_issue
    assert prepare_commit_msg("", "fix/t-1234-issue-title") == expected_commit_msg
    mock_retrieve_linear_issue.assert_called_once_with("T-1234")


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", "API_KEY")
@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "feat")
@mock.patch("prepare_commit_msg.retrieve_linear_issue")
@pytest.mark.parametrize(
    "raw_commit_msg, branch, expected_commit_msg",
    [
        (
            "Handle empty basket",
            "fix/t-1234-issue-title",
            "T-1234/fix: Handle empty basket",
        ),
        (
            "refactor: Split module",
            "fix/t-1234-issue-title",
            "T-1234/refactor: Split module",
        ),
        (
            "feat!: Drop v1 endpoints",
            "t-1234-issue-title",
            "T-1234/feat!: Drop v1 endpoints",
        ),
        pytest.param(
            "ABC-99/Update readme",
            "branch-without-issue",
            "ABC-99/feat: Update readme",
            marks=pytest.mark.xfail(
                reason="issue reference typed in the commit message is dropped when the branch has none",
                strict=True,
            ),
        ),
        (
            "Handle empty basket\n\nFirst body line\nSecond body line",
            "fix/t-1234-issue-title",
            "T-1234/fix: Handle empty basket\n\n\nFirst body line\nSecond body line",
        ),
    ],
)
def test_prepare_commit_msg_keeps_user_message(
    mock_retrieve_linear_issue, raw_commit_msg, branch, expected_commit_msg
):
    assert prepare_commit_msg(raw_commit_msg, branch) == expected_commit_msg
    mock_retrieve_linear_issue.assert_not_called()


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", None)
@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "feat")
def test_prepare_commit_msg_edit_mode_appends_commit_types():
    raw_commit_msg = f"\n{EDITOR_TEXT}\n# On branch fix/t-1234-issue-title"
    result = prepare_commit_msg(raw_commit_msg, "fix/t-1234-issue-title")
    title, _, body = result.partition("\n\n")
    assert title == "T-1234/fix: Issue title"
    assert EDITOR_TEXT in body
    assert "LINEAR_API_KEY" in body
    assert body.endswith(common.commit_types_doc_commented)
    assert all(line.startswith("#") for line in body.splitlines() if line)


@mock.patch("prepare_commit_msg.LINEAR_API_KEY", None)
@mock.patch("prepare_commit_msg.DEFAULT_COMMIT_TYPE", "feat")
@mock.patch("prepare_commit_msg.get_branch_name")
@pytest.mark.parametrize(
    "raw_commit_msg, branch, expected_commit_msg",
    [
        ("", "fix/t-1234-issue-title", "T-1234/fix: Issue title"),
        (
            "Handle empty basket",
            "t-1234-issue-title",
            "T-1234/feat: Handle empty basket",
        ),
        (
            "T-5482/feat: Already valid",
            "fix/t-1234-issue-title",
            "T-5482/feat: Already valid",
        ),
        ("Merge branch 'main'", "fix/t-1234-issue-title", "Merge branch 'main'"),
        ("Handle empty basket", None, "Handle empty basket"),
    ],
)
def test_main_writes_commit_msg_file(
    mock_get_branch_name, tmp_path, raw_commit_msg, branch, expected_commit_msg
):
    mock_get_branch_name.return_value = branch
    commit_msg_file = tmp_path / "COMMIT_EDITMSG"
    commit_msg_file.write_text(raw_commit_msg)
    with mock.patch("sys.argv", ["prepare_commit_msg.py", str(commit_msg_file)]):
        main()
    assert commit_msg_file.read_text() == expected_commit_msg
