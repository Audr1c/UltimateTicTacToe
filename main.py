import pygame
import sys
import os
import tkinter as tk
from tkinter import filedialog
from game_logic import MegaMorpionGame
from gui import GameGUI
from ai import AISearchThread

def select_save_filepath():
    """Opens a native save file dialog with Tkinter, ensuring proper window updates on Windows."""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    root.update()
    
    initial_dir = os.getcwd()
    filepath = filedialog.asksaveasfilename(
        initialdir=initial_dir,
        title="Exporter la partie (Sauvegarder)",
        defaultextension=".json",
        filetypes=[("Fichiers JSON de partie", "*.json"), ("Tous les fichiers", "*.*")]
    )
    
    root.update()
    root.destroy()
    return filepath

def select_open_filepath():
    """Opens a native open file dialog with Tkinter, ensuring proper window updates on Windows."""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    root.update()
    
    initial_dir = os.getcwd()
    filepath = filedialog.askopenfilename(
        initialdir=initial_dir,
        title="Importer une partie (Charger)",
        filetypes=[("Fichiers JSON de partie", "*.json"), ("Tous les fichiers", "*.*")]
    )
    
    root.update()
    root.destroy()
    return filepath


def main():
    # Initialize the core logic engine
    game = MegaMorpionGame()
    
    # Initialize GUI helper
    gui = GameGUI(game)

    # Bind GUI button actions to implementation callbacks
    def handle_undo():
        # Prevent undoing while the AI is actively thinking
        if gui.active_ai_thread is not None:
            return
        
        if game.undo_last_move():
            print("Dernier coup annulé.")
            # Clear AI score cache after undo
            gui.last_ai_scores = {}
        else:
            print("Aucun coup à annuler.")

    def handle_save():
        # Prevent saving during AI processing
        if gui.active_ai_thread is not None:
            return
            
        filepath = select_save_filepath()
        # Flush the Pygame event queue to prevent post-dialog click registering
        pygame.event.clear()
        
        if filepath:
            if game.save_to_file(filepath):
                print(f"Partie exportée avec succès vers : {filepath}")
            else:
                print("Échec de l'exportation de la partie.")

    def handle_load():
        # Prevent loading during AI processing
        if gui.active_ai_thread is not None:
            return
            
        filepath = select_open_filepath()
        # Flush the Pygame event queue to prevent post-dialog click registering
        pygame.event.clear()
        
        if filepath:
            if game.load_from_file(filepath):
                print(f"Partie importée avec succès depuis : {filepath}")
                gui.last_ai_scores = {}
            else:
                print("Échec de l'importation de la partie.")

    def handle_restart():
        # Prevent restarting during AI processing
        if gui.active_ai_thread is not None:
            return
            
        game.reset()
        gui.last_ai_scores = {}
        print("La partie a été réinitialisée.")

    # Assign callbacks
    gui.on_undo = handle_undo
    gui.on_save = handle_save
    gui.on_load = handle_load
    gui.on_restart = handle_restart
    gui.setup_controls()

    clock = pygame.time.Clock()
    running = True

    while running:
        # Check if it is the AI's turn, AI is enabled, and the thread is not yet active
        if (game.winner is None and 
            game.current_player == 'O' and 
            gui.ai_enabled and 
            gui.active_ai_thread is None):
            
            # Start background AI thread calculation
            depth = gui.depth_slider.current_val
            print(f"Calcul de l'IA démarré à la profondeur : {depth}...")
            
            gui.active_ai_thread = AISearchThread(game, depth, gui.ai_visualize)
            gui.active_ai_thread.start()

        # If the AI thread has finished running, execute the move
        if gui.active_ai_thread is not None and gui.active_ai_thread.is_done:
            best_move = gui.active_ai_thread.best_move
            gui.last_ai_scores = dict(gui.active_ai_thread.scores)
            
            # Apply AI move
            if best_move is not None:
                br, bc, sr, sc = best_move
                if game.make_move(br, bc, sr, sc):
                    print(f"L'IA a joué à la cellule ({br}, {bc}) -> ({sr}, {sc}).")
                    if game.winner is not None:
                        if game.winner == 'Draw':
                            print("Partie terminée : Égalité générale !")
                        else:
                            print(f"Partie terminée : Victoire de l'IA (BLEU/O) !")
            
            # Clear thread handle
            gui.active_ai_thread = None

        # Tick the event loop
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
                break

            # 1. Let the depth slider process events
            if gui.depth_slider.handle_event(event):
                continue

            # 2. Let the buttons process events
            button_clicked = False
            for btn in gui.buttons:
                if btn.handle_event(event):
                    button_clicked = True
                    break

            if button_clicked:
                continue

            # 3. Check for grid cell clicks (only on left click mouse down)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Do not register clicks if:
                # - Game is over
                # - It's O's turn and AI is enabled (AI is playing)
                # - AI is currently calculating in the background
                if game.winner is not None:
                    continue
                if game.current_player == 'O' and gui.ai_enabled:
                    continue
                if gui.active_ai_thread is not None:
                    continue

                cell_coords = gui.get_cell_from_click(event.pos)
                if cell_coords is not None:
                    big_row, big_col, small_row, small_col = cell_coords
                    
                    if game.make_move(big_row, big_col, small_row, small_col):
                        player_name = "ROUGE" if game.boards[big_row][big_col].cells[small_row][small_col] == 'X' else "BLEU"
                        print(f"{player_name} a joué dans le sous-grid ({big_row}, {big_col}) à la cellule ({small_row}, {small_col}).")
                        
                        if game.winner is not None:
                            if game.winner == 'Draw':
                                print("Partie terminée : Égalité générale !")
                            else:
                                print(f"Partie terminée : Victoire de {game.winner} !")

        # Handle mouse hover states for buttons
        for btn in gui.buttons:
            if btn.rect.collidepoint(pygame.mouse.get_pos()):
                btn.is_hovered = True
            else:
                btn.is_hovered = False

        # Share the active thread handle with GUI so it can read visual cues
        gui.active_ai_thread = gui.active_ai_thread

        # Redraw GUI elements
        gui.draw()
        
        # Limit framerate
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
