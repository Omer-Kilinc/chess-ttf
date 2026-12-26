# Chess.ttf

A font that plays chess.

Type `e2e4` and it draws the board and answers with Black's move. There is no script or engine running: the board, the rules and the opponent are all OpenType substitutions inside the font.

## Play (Mac only)

1. Install [Chess.ttf](Chess.ttf).
2. In TextEdit, open a rich text document and pick the font **Chess** at 96 pt.
3. Type moves one after another with no spaces: `e2e4g1f3`.

Castle by moving the king (`e1g1`). Pawns promote to a queen unless you add `r`, `n` or `l` (bishop). Backspace takes a move back.

In browsers the board breaks partway through a game, and Windows and Linux are untested.

## Strength

Roughly 1550–1700, from 280 games as Black against [Maia](https://github.com/CSSLab/maia-chess) and strength-limited Stockfish. A conventional engine, Stash, won 105 of another 119.

## Build

Python 3.12, about 20 seconds:

```sh
pip install -r src/requirements.txt
python src/build.py
```

This rebuilds the same file. The training code isn't included, only the resulting weights in `src/data`.

## Credits

Built with Codex. The opening book and weights were made with [Stockfish](https://stockfishchess.org) and games from the [Lichess database](https://database.lichess.org).

[MIT](LICENSE)
