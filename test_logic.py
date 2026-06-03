import unittest
import os
import tempfile
from game_logic import MegaMorpionGame, SubBoard

class TestSubBoard(unittest.TestCase):
    def test_initial_state(self):
        sb = SubBoard()
        for r in range(3):
            for c in range(3):
                self.assertIsNone(sb.cells[r][c])
        self.assertIsNone(sb.winner)

    def test_win_conditions(self):
        # Test row win
        sb = SubBoard()
        sb.make_move(0, 0, 'X')
        sb.make_move(0, 1, 'X')
        sb.make_move(0, 2, 'X')
        self.assertEqual(sb.winner, 'X')

        # Test col win
        sb = SubBoard()
        sb.make_move(0, 1, 'O')
        sb.make_move(1, 1, 'O')
        sb.make_move(2, 1, 'O')
        self.assertEqual(sb.winner, 'O')

        # Test diagonal win
        sb = SubBoard()
        sb.make_move(0, 0, 'X')
        sb.make_move(1, 1, 'X')
        sb.make_move(2, 2, 'X')
        self.assertEqual(sb.winner, 'X')

    def test_draw(self):
        sb = SubBoard()
        # Fill board without 3-in-a-row
        # X O X
        # X O O
        # O X X
        moves = [
            (0, 0, 'X'), (0, 1, 'O'), (0, 2, 'X'),
            (1, 0, 'X'), (1, 1, 'O'), (1, 2, 'O'),
            (2, 0, 'O'), (2, 1, 'X'), (2, 2, 'X')
        ]
        for r, c, p in moves:
            sb.cells[r][c] = p
        sb.check_winner()
        self.assertEqual(sb.winner, 'Draw')


class TestMegaMorpionGame(unittest.TestCase):
    def test_turns_and_active_board_flow(self):
        game = MegaMorpionGame()
        self.assertEqual(game.current_player, 'X')
        self.assertIsNone(game.active_subboard)

        # X plays in center board (1,1), in the top-left cell (0,0) of that subboard
        success = game.make_move(1, 1, 0, 0)
        self.assertTrue(success)
        # Turn changes to O
        self.assertEqual(game.current_player, 'O')
        # Active subboard should be top-left (0,0) because X played in cell (0,0)
        self.assertEqual(game.active_subboard, (0, 0))

        # O plays in top-left board (0,0) at bottom-right cell (2,2)
        success = game.make_move(0, 0, 2, 2)
        self.assertTrue(success)
        # Turn changes back to X
        self.assertEqual(game.current_player, 'X')
        # Active subboard should be bottom-right (2,2)
        self.assertEqual(game.active_subboard, (2, 2))

    def test_invalid_active_board_move(self):
        game = MegaMorpionGame()
        game.make_move(1, 1, 0, 0) # active board is now (0,0)

        # O tries to play in board (1,1) instead of active board (0,0)
        success = game.make_move(1, 1, 1, 1)
        self.assertFalse(success)

    def test_free_play_when_active_completed(self):
        game = MegaMorpionGame()
        
        # Manually complete the top-left subboard (0,0) as won by 'X'
        game.boards[0][0].winner = 'X'
        
        # Set active board to (0,0) to test rule
        game.active_subboard = (0, 0)
        
        # O plays in any valid board because (0,0) is completed.
        # But wait! is_valid_move enforces active_subboard.
        # Let's double check our make_move logic:
        # In make_move:
        # If target subboard is completed, is_valid_move returns False.
        # So we cannot play in (0,0).
        # Wait, if active_subboard is (0,0) but (0,0) is completed, how does that happen?
        # That happens if a player plays a move that directs to (0,0) AFTER (0,0) was completed.
        # Let's verify: in standard rules, if player plays cell (0,0), directing to subboard (0,0),
        # but subboard (0,0) is already completed, the game immediately sets active_subboard = None.
        # So the next player gets a free move (active_subboard = None) and does not face a restricted state of a completed board.
        # Let's write a test for this flow.
        
        game = MegaMorpionGame()
        # Complete top-left board (0,0)
        game.boards[0][0].winner = 'X'
        
        # Player X plays in center board (1,1), in top-left cell (0,0)
        # This directs player O to subboard (0,0).
        game.make_move(1, 1, 0, 0)
        
        # Since (0,0) is already won, active_subboard should be set to None (free choice)
        self.assertIsNone(game.active_subboard)
        
        # Player O can play anywhere, e.g. at (2,2) cell (1,1)
        self.assertTrue(game.is_valid_move(2, 2, 1, 1))

    def test_draw_blocks_alignment(self):
        game = MegaMorpionGame()
        # Complete subboards:
        # (0,0) won by X
        # (0,1) Draw
        # (0,2) won by X
        # Row 0 should NOT be won by X because of the Draw in (0,1).
        game.boards[0][0].winner = 'X'
        game.boards[0][1].winner = 'Draw'
        game.boards[0][2].winner = 'X'
        
        game.check_macro_winner()
        self.assertIsNone(game.winner)

    def test_save_load(self):
        game = MegaMorpionGame()
        game.make_move(1, 1, 0, 0)
        game.make_move(0, 0, 2, 2)
        
        # Create a temp file to save
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            success = game.save_to_file(tmp_path)
            self.assertTrue(success)
            
            # Load into new game instance
            new_game = MegaMorpionGame()
            success = new_game.load_from_file(tmp_path)
            self.assertTrue(success)
            
            self.assertEqual(new_game.current_player, game.current_player)
            self.assertEqual(new_game.active_subboard, game.active_subboard)
            self.assertEqual(new_game.winner, game.winner)
            self.assertEqual(new_game.history, game.history)
            
            # Check cell states
            for r in range(3):
                for c in range(3):
                    self.assertEqual(new_game.boards[r][c].cells, game.boards[r][c].cells)
                    self.assertEqual(new_game.boards[r][c].winner, game.boards[r][c].winner)
        finally:
            os.remove(tmp_path)

if __name__ == '__main__':
    unittest.main()
