"""Optional reciprocal table for Black as the lone defending king."""

from pathlib import Path

DATA=Path(__file__).resolve().parent.parent/'data'


class Defend:
    defend_data = DATA / "lone_king.bin.gz"
    defend_pieces = "QRP"

    def compile(self):
        main = super().compile()
        return self.p.call(
            self.normal, [self.defense(), main], "Three-man defense or ordinary search"
        )
