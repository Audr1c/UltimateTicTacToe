import json
import os

class SubBoard:
    def __init__(self):
        # 3x3 grid of cells: None, 'X' (Red), or 'O' (Blue)
        self.cells = [[None for _ in range(3)] for _ in range(3)]
        self.winner = None  # None, 'X', 'O', or 'Draw'

    def make_move(self, row, col, player):
        """Places a move for player ('X' or 'O') at (row, col)."""
        if self.cells[row][col] is not None:
            raise ValueError(f"Cell ({row}, {col}) is already occupied.")
        if self.winner is not None:
            raise ValueError("SubBoard is already completed.")
            
        self.cells[row][col] = player
        self.check_winner()

    def check_winner(self):
        """Checks for 3-in-a-row win conditions or a draw."""
        # Check rows
        for row in range(3):
            if self.cells[row][0] is not None and self.cells[row][0] == self.cells[row][1] == self.cells[row][2]:
                self.winner = self.cells[row][0]
                return self.winner

        # Check columns
        for col in range(3):
            if self.cells[0][col] is not None and self.cells[0][col] == self.cells[1][col] == self.cells[2][col]:
                self.winner = self.cells[0][col]
                return self.winner

        # Check diagonals
        if self.cells[0][0] is not None and self.cells[0][0] == self.cells[1][1] == self.cells[2][2]:
            self.winner = self.cells[0][0]
            return self.winner
        if self.cells[0][2] is not None and self.cells[0][2] == self.cells[1][1] == self.cells[2][0]:
            self.winner = self.cells[0][2]
            return self.winner

        # Check draw (all cells filled, no winner)
        is_full = all(self.cells[r][c] is not None for r in range(3) for c in range(3))
        if is_full:
            self.winner = 'Draw'
            return 'Draw'

        return None

    def serialize(self):
        """Serializes the subboard cells state."""
        return {
            "cells": self.cells,
            "winner": self.winner
        }

    def deserialize(self, data):
        """Loads state from dictionary."""
        self.cells = [list(row) for row in data["cells"]]
        self.winner = data["winner"]


class MegaMorpionGame:
    def __init__(self):
        self.reset()

    def reset(self):
        """Resets the entire game state."""
        self.boards = [[SubBoard() for _ in range(3)] for _ in range(3)]
        self.current_player = 'X'  # 'X' is Red, 'O' is Blue
        # Active subboard coordinates (r, c) where the next move MUST be played.
        # If None, the player has 'free play' and can choose any incomplete subboard.
        self.active_subboard = None
        self.winner = None  # None, 'X', 'O', or 'Draw'
        self.history = []  # List of move dicts: {"player": 'X'/'O', "big_row": r, "big_col": c, "small_row": r, "small_col": c}

    def is_valid_move(self, big_row, big_col, small_row, small_col):
        """Validates if a move is allowed according to Ultimate Tic-Tac-Toe rules."""
        # 1. Game must not be over
        if self.winner is not None:
            return False

        # 2. Check big board boundaries
        if not (0 <= big_row < 3 and 0 <= big_col < 3 and 0 <= small_row < 3 and 0 <= small_col < 3):
            return False

        # 3. Target subboard must be incomplete
        target_subboard = self.boards[big_row][big_col]
        if target_subboard.winner is not None:
            return False

        # 4. Target small cell must be empty
        if target_subboard.cells[small_row][small_col] is not None:
            return False

        # 5. Must obey the active subboard constraint if it is set
        if self.active_subboard is not None:
            active_r, active_c = self.active_subboard
            if (big_row, big_col) != (active_r, active_c):
                return False

        return True

    def make_move(self, big_row, big_col, small_row, small_col):
        """Executes a move at (big_row, big_col) -> (small_row, small_col)."""
        if not self.is_valid_move(big_row, big_col, small_row, small_col):
            return False

        # Apply move to subboard
        subboard = self.boards[big_row][big_col]
        player = self.current_player
        subboard.make_move(small_row, small_col, player)

        # Record in history
        self.history.append({
            "player": player,
            "big_row": big_row,
            "big_col": big_col,
            "small_row": small_row,
            "small_col": small_col
        })

        # Calculate next active subboard.
        # The next board is determined by the small cell played.
        next_r, next_c = small_row, small_col
        next_subboard = self.boards[next_r][next_c]

        # Rule: If sent to a completed subboard (won or drawn), next player gets free play.
        if next_subboard.winner is not None:
            self.active_subboard = None
        else:
            self.active_subboard = (next_r, next_c)

        # Check macro game winner
        self.check_macro_winner()

        # Alternate players if game is not over
        if self.winner is None:
            self.current_player = 'O' if self.current_player == 'X' else 'X'

        return True

    def check_macro_winner(self):
        """Checks for alignments of won SubBoards."""
        # Extract winner status of each subboard
        macro_grid = [[self.boards[r][c].winner for c in range(3)] for r in range(3)]

        # Check rows
        for r in range(3):
            val = macro_grid[r][0]
            if val in ('X', 'O') and val == macro_grid[r][1] == macro_grid[r][2]:
                self.winner = val
                return self.winner

        # Check columns
        for c in range(3):
            val = macro_grid[0][c]
            if val in ('X', 'O') and val == macro_grid[1][c] == macro_grid[2][c]:
                self.winner = val
                return self.winner

        # Check diagonals
        val_diag1 = macro_grid[0][0]
        if val_diag1 in ('X', 'O') and val_diag1 == macro_grid[1][1] == macro_grid[2][2]:
            self.winner = val_diag1
            return self.winner

        val_diag2 = macro_grid[0][2]
        if val_diag2 in ('X', 'O') and val_diag2 == macro_grid[1][1] == macro_grid[2][0]:
            self.winner = val_diag2
            return self.winner

        # Check macro draw:
        # The game is a draw if:
        # All subboards are completed (won or drawn) and no alignment has been formed.
        # OR: No player can mathematically form a winning alignment anymore (e.g. all paths blocked by draws).
        # To keep it simple and standard: if all 9 subboards are completed, and there's no winner, it's a Draw.
        # Wait, also if a player cannot make any legal moves and the game has no winner, it's a Draw.
        # Let's check if all subboards are completed (which includes wins and draws):
        all_completed = all(self.boards[r][c].winner is not None for r in range(3) for c in range(3))
        if all_completed:
            self.winner = 'Draw'
            return 'Draw'

        # Also, check if there are any valid moves remaining at all.
        # For instance, if the current player has a restriction to active_subboard, but active_subboard is None,
        # we check all incomplete boards. If all boards are completed, it's covered above.
        # What if they are restricted to (r, c), but wait: if (r, c) is completed, active_subboard is set to None.
        # So active_subboard is only non-None if the targeted subboard is incomplete. Thus, legal moves always exist
        # as long as there is at least one incomplete subboard.
        return None

    def serialize(self):
        """Serializes current game state into a dictionary."""
        return {
            "current_player": self.current_player,
            "active_subboard": list(self.active_subboard) if self.active_subboard is not None else None,
            "winner": self.winner,
            "history": self.history,
            "boards": [[self.boards[r][c].serialize() for c in range(3)] for r in range(3)]
        }

    def deserialize(self, data):
        """Reconstructs the game state from serialized data.
        
        To prevent inconsistent states, we can initialize and replay history,
        or load cell values and status directly. We will load directly, but history
        is also preserved in self.history.
        """
        self.reset()
        self.current_player = data["current_player"]
        self.active_subboard = tuple(data["active_subboard"]) if data["active_subboard"] is not None else None
        self.winner = data["winner"]
        self.history = list(data["history"])
        
        for r in range(3):
            for c in range(3):
                self.boards[r][c].deserialize(data["boards"][r][c])

    def save_to_file(self, filepath):
        """Saves game state to a JSON file."""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.serialize(), f, indent=4)
            return True
        except Exception as e:
            print(f"Error saving game: {e}")
            return False

    def load_from_file(self, filepath):
        """Loads game state from a JSON file."""
        try:
            if not os.path.exists(filepath):
                return False
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.deserialize(data)
            return True
        except Exception as e:
            print(f"Error loading game: {e}")
            return False

    def undo_last_move(self):
        """Undoes the very last move. Useful extra feature for playability."""
        if not self.history:
            return False

        # Pop the last move
        self.history.pop()

        # Re-initialize the game and replay all remaining moves to perfectly reconstruct state
        moves = list(self.history)
        self.reset()
        for m in moves:
            self.make_move(m["big_row"], m["big_col"], m["small_row"], m["small_col"])
        return True
