from tictactoe.cli import clean, main, verdict


def scripted(monkeypatch, answers):
    """Answer every input() prompt from `answers`, in order."""
    replies = iter(answers)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(replies))


def test_a_two_player_game_runs_to_a_win(monkeypatch, capsys):
    scripted(monkeypatch, ["1", "4", "2", "5", "3"])
    assert main(["--two-player"]) == 0
    assert "X wins." in capsys.readouterr().out


def test_a_game_against_the_computer_finishes(monkeypatch, capsys):
    scripted(monkeypatch, [str(cell) for cell in range(1, 10)])
    assert main([]) == 0
    printed = capsys.readouterr().out
    assert "The computer plays" in printed
    assert "X wins." in printed or "O wins." in printed or "A draw." in printed


def test_quitting_abandons_the_game(monkeypatch, capsys):
    scripted(monkeypatch, ["q"])
    assert main(["--two-player"]) == 1
    assert "abandoned" in capsys.readouterr().out


def test_the_end_of_the_input_abandons_the_game(monkeypatch, capsys):
    def stop(_prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", stop)
    assert main(["--two-player"]) == 1
    assert "abandoned" in capsys.readouterr().out


def test_a_cell_that_is_not_a_number_is_asked_again(monkeypatch, capsys):
    scripted(monkeypatch, ["middle", "1", "4", "2", "5", "3"])
    assert main(["--two-player"]) == 0
    printed = capsys.readouterr().out
    assert "Type a cell number" in printed
    assert "X wins." in printed


def test_a_cell_that_is_taken_is_asked_again(monkeypatch, capsys):
    scripted(monkeypatch, ["1", "1", "4", "2", "5", "3"])
    assert main(["--two-player"]) == 0
    printed = capsys.readouterr().out
    assert "is not free" in printed
    assert "X wins." in printed


def test_the_verdict_reads_as_a_draw(board_from):
    assert verdict(board_from("XOX XOO OXX")) == "A draw."


def test_a_finished_game_is_logged_with_outcome_cells_and_player(monkeypatch, tmp_path):
    scripted(monkeypatch, ["1", "4", "2", "5", "3"])
    log = tmp_path / "games.log"
    assert main(["--two-player", "--log", str(log), "--player", "Ada"]) == 0
    assert log.read_text() == "X\t1 4 2 5 3\tAda\n"


def test_a_drawn_game_is_logged_as_a_draw(monkeypatch, tmp_path):
    scripted(monkeypatch, ["1", "2", "3", "5", "4", "6", "8", "7", "9"])
    log = tmp_path / "games.log"
    assert main(["--two-player", "--log", str(log)]) == 0
    assert log.read_text() == "draw\t1 2 3 5 4 6 8 7 9\tanonymous\n"


def test_games_are_appended_not_overwritten(monkeypatch, tmp_path):
    log = tmp_path / "games.log"
    for _ in range(2):
        scripted(monkeypatch, ["1", "4", "2", "5", "3"])
        main(["--two-player", "--log", str(log)])
    assert len(log.read_text().splitlines()) == 2


def test_the_default_log_is_made_under_the_home_directory(monkeypatch, home):
    scripted(monkeypatch, ["1", "4", "2", "5", "3"])
    main(["--two-player"])
    assert (home / ".tictactoe" / "games.log").read_text().startswith("X\t")


def test_an_abandoned_game_is_not_logged(monkeypatch, tmp_path):
    scripted(monkeypatch, ["1", "q"])
    log = tmp_path / "games.log"
    assert main(["--two-player", "--log", str(log)]) == 1
    assert not log.exists()


def test_logging_does_not_change_what_is_printed(monkeypatch, capsys, tmp_path):
    scripted(monkeypatch, ["1", "4", "2", "5", "3"])
    main(["--two-player", "--log", str(tmp_path / "a.log")])
    with_log = capsys.readouterr()
    assert str(tmp_path) not in with_log.out
    assert with_log.err == ""
    assert with_log.out.endswith("X wins.\n")


def test_a_log_that_cannot_be_written_is_reported_on_stderr_only(monkeypatch, capsys, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("")
    scripted(monkeypatch, ["1", "4", "2", "5", "3"])
    assert main(["--two-player", "--log", str(blocker / "games.log")]) == 0
    captured = capsys.readouterr()
    assert "Could not write the game log" in captured.err
    assert "Could not write" not in captured.out
    assert "X wins." in captured.out


def test_a_name_cannot_break_the_log_into_more_lines(monkeypatch, tmp_path):
    scripted(monkeypatch, ["1", "4", "2", "5", "3"])
    log = tmp_path / "games.log"
    main(["--two-player", "--log", str(log), "--player", "Eve\nX\t1\tmallory"])
    assert len(log.read_text().splitlines()) == 1
    assert log.read_text().count("\t") == 2


def test_a_blank_name_falls_back_to_anonymous():
    assert clean("  \n\t ") == "anonymous"
    assert clean("") == "anonymous"
