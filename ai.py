import random
import threading
import time
from game_logic import MegaMorpionGame

# Heuristic scores for evaluation
SCORE_MACRO_WIN = 100000
SCORE_MACRO_ALIGN_2 = 1000  # 2 won subboards aligned with 1 empty
SCORE_MACRO_ALIGN_1 = 100   # 1 won subboard in a potential line
SCORE_SUBBOARD_WIN = 500
SCORE_SUBBOARD_ALIGN_2 = 50
SCORE_SUBBOARD_ALIGN_1 = 5
SCORE_FREE_PLAY_PENALTY = -300  # Penalty for giving opponent a free play

def clone_game(game):
    """Creates a fast, lightweight clone of the MegaMorpionGame state."""
    clone = MegaMorpionGame()
    clone.current_player = game.current_player
    clone.active_subboard = game.active_subboard
    clone.winner = game.winner
    clone.history = list(game.history)
    for r in range(3):
        for c in range(3):
            clone.boards[r][c].winner = game.boards[r][c].winner
            clone.boards[r][c].cells = [list(row) for row in game.boards[r][c].cells]
    return clone

def check_line_evaluation(cell_values, player):
    """Evaluates a 3-element line (row, col, or diag) and returns a score for player.
    cell_values: list of 3 items, which can be 'X', 'O', 'Draw', or None.
    """
    opponent = 'X' if player == 'O' else 'O'
    
    # If there is a 'Draw' or both players have marks, the line is blocked
    if 'Draw' in cell_values:
        return 0
    if player in cell_values and opponent in cell_values:
        return 0
        
    player_count = cell_values.count(player)
    opponent_count = cell_values.count(opponent)
    
    if player_count == 3:
        return SCORE_MACRO_ALIGN_2 * 10  # Win path
    elif player_count == 2:
        return SCORE_MACRO_ALIGN_2
    elif player_count == 1:
        return SCORE_MACRO_ALIGN_1
        
    if opponent_count == 3:
        return -SCORE_MACRO_ALIGN_2 * 10
    elif opponent_count == 2:
        return -SCORE_MACRO_ALIGN_2
    elif opponent_count == 1:
        return -SCORE_MACRO_ALIGN_1
        
    return 0

def check_subboard_line_evaluation(cell_values, player):
    """Evaluates a minor line within a single subboard."""
    opponent = 'X' if player == 'O' else 'O'
    if player in cell_values and opponent in cell_values:
        return 0
        
    player_count = cell_values.count(player)
    opponent_count = cell_values.count(opponent)
    
    if player_count == 3:
        return SCORE_SUBBOARD_WIN
    elif player_count == 2:
        return SCORE_SUBBOARD_ALIGN_2
    elif player_count == 1:
        return SCORE_SUBBOARD_ALIGN_1
        
    if opponent_count == 3:
        return -SCORE_SUBBOARD_WIN
    elif opponent_count == 2:
        # Block opponent alignments
        return -SCORE_SUBBOARD_ALIGN_2
    elif opponent_count == 1:
        return -SCORE_SUBBOARD_ALIGN_1
        
    return 0

def evaluate_board(game):
    """Assigns a score to the board from the perspective of O (AI)."""
    # 1. Check macro winners
    if game.winner == 'O':
        return SCORE_MACRO_WIN
    elif game.winner == 'X':
        return -SCORE_MACRO_WIN
    elif game.winner == 'Draw':
        return 0

    score = 0
    
    # 2. Evaluate Macro grid (alignments of won subboards)
    macro_grid = [[game.boards[r][c].winner for c in range(3)] for r in range(3)]
    
    # Check rows, cols, diags of the macro board
    lines = []
    # Rows
    for r in range(3):
        lines.append([macro_grid[r][0], macro_grid[r][1], macro_grid[r][2]])
    # Cols
    for c in range(3):
        lines.append([macro_grid[0][c], macro_grid[1][c], macro_grid[2][c]])
    # Diags
    lines.append([macro_grid[0][0], macro_grid[1][1], macro_grid[2][2]])
    lines.append([macro_grid[0][2], macro_grid[1][1], macro_grid[2][0]])
    
    for line in lines:
        score += check_line_evaluation(line, 'O')

    # 3. Evaluate each individual subboard
    for r_big in range(3):
        for c_big in range(3):
            subboard = game.boards[r_big][c_big]
            
            # If the subboard is won or drawn, it has a flat score contribution
            if subboard.winner == 'O':
                score += SCORE_SUBBOARD_WIN
                continue
            elif subboard.winner == 'X':
                score -= SCORE_SUBBOARD_WIN
                continue
            elif subboard.winner == 'Draw':
                continue
                
            # Otherwise evaluate internal cell structures
            sub_lines = []
            # Rows
            for r in range(3):
                sub_lines.append([subboard.cells[r][0], subboard.cells[r][1], subboard.cells[r][2]])
            # Cols
            for c in range(3):
                sub_lines.append([subboard.cells[0][c], subboard.cells[1][c], subboard.cells[2][c]])
            # Diags
            sub_lines.append([subboard.cells[0][0], subboard.cells[1][1], subboard.cells[2][2]])
            sub_lines.append([subboard.cells[0][2], subboard.cells[1][1], subboard.cells[2][0]])
            
            for line in sub_lines:
                score += check_subboard_line_evaluation(line, 'O')

    # 4. Check active board penalty/reward.
    # If active subboard is None, it means the player has free play.
    # We penalize O if O's move leaves a free play for X.
    if game.active_subboard is None and game.current_player == 'X':
        score += SCORE_FREE_PLAY_PENALTY

    return score


def get_legal_moves(game):
    """Returns a list of all legal moves (big_row, big_col, small_row, small_col) in the current state."""
    moves = []
    if game.winner is not None:
        return moves

    if game.active_subboard is not None:
        br, bc = game.active_subboard
        subboard = game.boards[br][bc]
        for sr in range(3):
            for sc in range(3):
                if subboard.cells[sr][sc] is None:
                    moves.append((br, bc, sr, sc))
    else:
        # Free play: check all incomplete subboards
        for br in range(3):
            for bc in range(3):
                subboard = game.boards[br][bc]
                if subboard.winner is None:
                    for sr in range(3):
                        for sc in range(3):
                            if subboard.cells[sr][sc] is None:
                                moves.append((br, bc, sr, sc))
    return moves


def minimax(game, depth, alpha, beta, is_maximizing):
    """Recursive Minimax with Alpha-Beta pruning."""
    if depth == 0 or game.winner is not None:
        return evaluate_board(game)

    moves = get_legal_moves(game)
    if not moves:
        return evaluate_board(game)

    # Sort moves slightly to improve alpha-beta pruning efficiency.
    # For example, prioritize center cells.
    def move_priority(m):
        # Prefer center cell of subboard and center subboard
        br, bc, sr, sc = m
        score = 0
        if br == 1 and bc == 1: score += 2
        if sr == 1 and sc == 1: score += 1
        return score

    moves.sort(key=move_priority, reverse=True)

    if is_maximizing:
        max_eval = -float('inf')
        for move in moves:
            br, bc, sr, sc = move
            # Apply move
            prev_cell = game.boards[br][bc].cells[sr][sc]
            prev_sub_winner = game.boards[br][bc].winner
            prev_active = game.active_subboard
            prev_current_player = game.current_player
            prev_winner = game.winner

            game.boards[br][bc].cells[sr][sc] = 'O'
            game.boards[br][bc].check_winner()
            
            next_subboard = game.boards[sr][sc]
            if next_subboard.winner is not None:
                game.active_subboard = None
            else:
                game.active_subboard = (sr, sc)
            game.check_macro_winner()
            game.current_player = 'X'

            eval_score = minimax(game, depth - 1, alpha, beta, False)

            # Undo move
            game.boards[br][bc].cells[sr][sc] = prev_cell
            game.boards[br][bc].winner = prev_sub_winner
            game.active_subboard = prev_active
            game.current_player = prev_current_player
            game.winner = prev_winner

            max_eval = max(max_eval, eval_score)
            alpha = max(alpha, eval_score)
            if beta <= alpha:
                break
        return max_eval
    else:
        min_eval = float('inf')
        for move in moves:
            br, bc, sr, sc = move
            # Apply move
            prev_cell = game.boards[br][bc].cells[sr][sc]
            prev_sub_winner = game.boards[br][bc].winner
            prev_active = game.active_subboard
            prev_current_player = game.current_player
            prev_winner = game.winner

            game.boards[br][bc].cells[sr][sc] = 'X'
            game.boards[br][bc].check_winner()
            
            next_subboard = game.boards[sr][sc]
            if next_subboard.winner is not None:
                game.active_subboard = None
            else:
                game.active_subboard = (sr, sc)
            game.check_macro_winner()
            game.current_player = 'O'

            eval_score = minimax(game, depth - 1, alpha, beta, True)

            # Undo move
            game.boards[br][bc].cells[sr][sc] = prev_cell
            game.boards[br][bc].winner = prev_sub_winner
            game.active_subboard = prev_active
            game.current_player = prev_current_player
            game.winner = prev_winner

            min_eval = min(min_eval, eval_score)
            beta = min(beta, eval_score)
            if beta <= alpha:
                break
        return min_eval


class AISearchThread(threading.Thread):
    def __init__(self, game, depth, visualize_enabled=True):
        super().__init__()
        self.game_clone = clone_game(game)
        self.depth = depth
        self.visualize_enabled = visualize_enabled
        
        # Output states
        self.best_move = None
        self.current_evaluating = None
        self.scores = {}  # Map (br, bc, sr, sc) -> score
        self.is_done = False
        self.best_score = -float('inf')
        self.num_best_alternatives = 0

    def run(self):
        legal_moves = get_legal_moves(self.game_clone)
        if not legal_moves:
            self.is_done = True
            return

        # Shuffle to introduce randomness when scores are equal
        random.shuffle(legal_moves)

        best_score = -float('inf')
        best_moves_list = []

        for move in legal_moves:
            self.current_evaluating = move
            br, bc, sr, sc = move
            
            # Simulate high depth thinking delay if visualization is enabled
            # to make it look smooth and visible to the eye at low depths.
            # (If depth is low, it runs too fast, so we add a tiny sleep for visual effect)
            if self.visualize_enabled and self.depth <= 2:
                time.sleep(0.1)

            # Apply move
            prev_cell = self.game_clone.boards[br][bc].cells[sr][sc]
            prev_sub_winner = self.game_clone.boards[br][bc].winner
            prev_active = self.game_clone.active_subboard
            prev_current_player = self.game_clone.current_player
            prev_winner = self.game_clone.winner

            self.game_clone.boards[br][bc].cells[sr][sc] = 'O'
            self.game_clone.boards[br][bc].check_winner()
            
            next_subboard = self.game_clone.boards[sr][sc]
            if next_subboard.winner is not None:
                self.game_clone.active_subboard = None
            else:
                self.game_clone.active_subboard = (sr, sc)
            self.game_clone.check_macro_winner()
            self.game_clone.current_player = 'X'

            # Run minimax (maximizing = False because the next turn is X)
            score = minimax(self.game_clone, self.depth - 1, -float('inf'), float('inf'), False)

            # Undo move
            self.game_clone.boards[br][bc].cells[sr][sc] = prev_cell
            self.game_clone.boards[br][bc].winner = prev_sub_winner
            self.game_clone.active_subboard = prev_active
            self.game_clone.current_player = prev_current_player
            self.game_clone.winner = prev_winner

            # Save score for visualization
            self.scores[move] = score

            if score > best_score:
                best_score = score
                best_moves_list = [move]
            elif score == best_score:
                best_moves_list.append(move)

        # Choose randomly among the best moves
        if best_moves_list:
            self.best_move = random.choice(best_moves_list)
            self.best_score = best_score
            self.num_best_alternatives = len(best_moves_list)
        
        self.is_done = True


def get_best_move_sync(game, depth):
    """Synchronously computes and returns (best_move, scores_dict, best_score, num_alternatives)."""
    # Clone game state to avoid side-effects on the actual board
    game_clone = clone_game(game)
    legal_moves = get_legal_moves(game_clone)
    if not legal_moves:
        return None, {}, -float('inf'), 0

    # Shuffle to introduce randomness when scores are equal
    random.shuffle(legal_moves)

    best_score = -float('inf')
    best_moves_list = []
    scores = {}

    for move in legal_moves:
        br, bc, sr, sc = move
        
        # Apply move
        prev_cell = game_clone.boards[br][bc].cells[sr][sc]
        prev_sub_winner = game_clone.boards[br][bc].winner
        prev_active = game_clone.active_subboard
        prev_current_player = game_clone.current_player
        prev_winner = game_clone.winner

        game_clone.boards[br][bc].cells[sr][sc] = 'O'
        game_clone.boards[br][bc].check_winner()
        
        next_subboard = game_clone.boards[sr][sc]
        if next_subboard.winner is not None:
            game_clone.active_subboard = None
        else:
            game_clone.active_subboard = (sr, sc)
        game_clone.check_macro_winner()
        game_clone.current_player = 'X'

        # Run minimax (maximizing = False because the next turn is X)
        score = minimax(game_clone, depth - 1, -float('inf'), float('inf'), False)

        # Undo move
        game_clone.boards[br][bc].cells[sr][sc] = prev_cell
        game_clone.boards[br][bc].winner = prev_sub_winner
        game_clone.active_subboard = prev_active
        game_clone.current_player = prev_current_player
        game_clone.winner = prev_winner

        scores[move] = score

        if score > best_score:
            best_score = score
            best_moves_list = [move]
        elif score == best_score:
            best_moves_list.append(move)

    if best_moves_list:
        return random.choice(best_moves_list), scores, best_score, len(best_moves_list)
    return None, {}, -float('inf'), 0

