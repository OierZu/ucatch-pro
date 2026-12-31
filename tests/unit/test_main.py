from ucatch.__main__ import check


def test_check_fails_and_explains_when_the_data_is_missing(tmp_path, capsys):
    assert check(tmp_path) == 1
    printed = capsys.readouterr().out
    assert "[FAILED] Dataset" in printed
    assert "Simulating" not in printed
    assert printed.endswith("Not ready yet.\n")
