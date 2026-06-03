import unittest
from game_logic import MegaMorpionGame
from ai import evaluate_board, minimax, get_legal_moves, AISearchThread, get_best_move_sync
import time

class TestMegaMorpionAI(unittest.TestCase):
    def test_evaluation_win_loss(self):
        game = MegaMorpionGame()
        
        # Initial empty state should have the free play penalty since X plays first with free choice
        initial_score = evaluate_board(game)
        self.assertEqual(initial_score, -300)
        
        # O wins macro board -> huge positive score
        game.winner = 'O'
        win_score = evaluate_board(game)
        self.assertGreater(win_score, 50000)
        
        # X wins macro board -> huge negative score
        game.winner = 'X'
        loss_score = evaluate_board(game)
        self.assertLess(loss_score, -50000)

    def test_immediate_subboard_win(self):
        game = MegaMorpionGame()
        # Setting up a subboard (1,1) where O can win it on cell (2,2)
        # O has (0,0) and (1,1) inside subboard (1,1)
        # It's O's turn, and the active board is restricted to (1,1)
        game.current_player = 'O'
        game.active_subboard = (1, 1)
        game.boards[1][1].cells[0][0] = 'O'
        game.boards[1][1].cells[1][1] = 'O'
        
        # Start AI thread search with depth 1
        thread = AISearchThread(game, depth=2, visualize_enabled=False)
        thread.start()
        thread.join() # Wait for thread to finish
        
        # Best move should be cell (2,2) of subboard (1,1)
        self.assertEqual(thread.best_move, (1, 1, 2, 2))

    def test_blocking_opponent_win(self):
        game = MegaMorpionGame()
        # Setting up a subboard (0,0) where X has (0,0) and (0,1)
        # It's O's turn, restricted to (0,0). O must play at (0,2) to block X.
        game.current_player = 'O'
        game.active_subboard = (0, 0)
        game.boards[0][0].cells[0][0] = 'X'
        game.boards[0][0].cells[0][1] = 'X'
        
        # Start AI search
        thread = AISearchThread(game, depth=2, visualize_enabled=False)
        thread.start()
        thread.join()
        
        # Best move must block X at cell (0,2) of subboard (0,0)
        self.assertEqual(thread.best_move, (0, 0, 0, 2))

    def test_get_best_move_sync(self):
        game = MegaMorpionGame()
        # Same setup as blocking opponent win
        game.current_player = 'O'
        game.active_subboard = (0, 0)
        game.boards[0][0].cells[0][0] = 'X'
        game.boards[0][0].cells[0][1] = 'X'
        
        best_move, _, _, _ = get_best_move_sync(game, depth=2)
        self.assertEqual(best_move, (0, 0, 0, 2))

if __name__ == '__main__':
    unittest.main()

