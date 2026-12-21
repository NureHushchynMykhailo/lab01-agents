from agent.environment import NOT_FOUND, lookup_git_command, rewrites_history


def test_existing_command():
    assert lookup_git_command("rebase").startswith("rebase:")


def test_name_is_normalized():
    assert lookup_git_command("  Git Cherry_Pick ").startswith("cherry-pick:")


def test_unknown_command():
    assert lookup_git_command("bisect").startswith(NOT_FOUND)


def test_rewrites_history_yes_and_no():
    assert "rewrites_history=YES" in rewrites_history("rebase")
    assert "rewrites_history=NO" in rewrites_history("merge")


def test_rewrites_history_unknown():
    assert rewrites_history("stash").startswith(NOT_FOUND)