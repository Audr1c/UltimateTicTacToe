import pygame
import sys
import os
import random
import tkinter as tk
from tkinter import filedialog
from game_logic import MegaMorpionGame
from gui import GameGUI
from ai import AISearchThread, get_best_move_sync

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


def ask_number_of_moves():
    """Opens a Tkinter dialog to ask the user for the number of initial moves."""
    root = tk.Tk()
    root.title("Nombre de coups")
    root.attributes("-topmost", True)
    
    # Center the window
    window_width = 340
    window_height = 200
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    position_top = int(screen_height/2 - window_height/2)
    position_right = int(screen_width/2 - window_width/2)
    root.geometry(f'{window_width}x{window_height}+{position_right}+{position_top}')
    root.resizable(False, False)
    
    # Styling (dark background matching the game theme)
    bg_color = "#24183A"
    text_color = "#E2D9F3"
    btn_color = "#382654"
    accent_color = "#B983FF"
    
    root.configure(bg=bg_color)
    
    result = {"value": None}
    
    # Label
    label = tk.Label(root, text="Nombre de coups initiaux :", bg=bg_color, fg=text_color, font=("Segoe UI", 11, "bold"))
    label.pack(pady=10)
    
    # Quick select buttons frame
    frame_quick = tk.Frame(root, bg=bg_color)
    frame_quick.pack(pady=5)
    
    def set_choice(val):
        entry.delete(0, tk.END)
        entry.insert(0, str(val))
        
    choices = [5, 10, 15, 20, 25, 30]
    for c in choices:
        btn = tk.Button(frame_quick, text=str(c), command=lambda val=c: set_choice(val), 
                        bg=btn_color, fg=text_color, activebackground=accent_color, 
                        activeforeground=bg_color, relief="flat", width=3, font=("Segoe UI", 9, "bold"))
        btn.pack(side="left", padx=3)
        
    # Custom input frame
    frame_custom = tk.Frame(root, bg=bg_color)
    frame_custom.pack(pady=10)
    
    lbl_custom = tk.Label(frame_custom, text="Personnalisé :", bg=bg_color, fg=text_color, font=("Segoe UI", 9))
    lbl_custom.pack(side="left", padx=5)
    
    entry = tk.Entry(frame_custom, width=8, bg="#170E24", fg=text_color, insertbackground=text_color, 
                     relief="flat", font=("Segoe UI", 10, "bold"), justify="center")
    entry.pack(side="left", padx=5)
    entry.insert(0, "30")  # Default choice
    
    # Action buttons
    frame_actions = tk.Frame(root, bg=bg_color)
    frame_actions.pack(pady=10)
    
    def on_validate():
        try:
            val = int(entry.get())
            if val < 0:
                val = 0
            result["value"] = val
            root.destroy()
        except ValueError:
            # Revert to default on error
            entry.delete(0, tk.END)
            entry.insert(0, "30")
            
    def on_cancel():
        root.destroy()
        
    btn_ok = tk.Button(frame_actions, text="Valider", command=on_validate, 
                       bg="#00B4D8", fg="#170E24", activebackground=accent_color, 
                       relief="flat", width=8, font=("Segoe UI", 9, "bold"))
    btn_ok.pack(side="left", padx=10)
    
    btn_cancel = tk.Button(frame_actions, text="Annuler", command=on_cancel, 
                           bg=btn_color, fg=text_color, activebackground=accent_color, 
                           relief="flat", width=8, font=("Segoe UI", 9, "bold"))
    btn_cancel.pack(side="left", padx=10)
    
    root.mainloop()
    return result["value"]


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
            gui.last_ai_move_info = None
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
        gui.last_ai_move_info = None
        print("La partie a été réinitialisée.")

    def handle_random_start():
        # Prevent starting during AI processing
        if gui.active_ai_thread is not None:
            return
            
        num_moves = ask_number_of_moves()
        if num_moves is None:
            return  # User cancelled the dialog

        gui.last_ai_scores = {}
        gui.last_ai_move_info = None
        
        from ai import get_legal_moves
        for i in range(num_moves):
            # Pump events so the window doesn't freeze or show "Not Responding"
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.VIDEORESIZE:
                    gui.handle_resize(event.w, event.h)

            if game.winner is not None:
                break
                
            moves = get_legal_moves(game)
            if not moves:
                break
                
            # Set simulation status in GUI
            gui.simulation_status = (i + 1, num_moves)
            
            if game.current_player == 'X':
                # Player X (Red): Play a random move
                move = random.choice(moves)
                game.make_move(*move)
                gui.draw()
                pygame.time.wait(200)
            else:
                # Player O (Blue)
                if gui.ai_enabled:
                    # AI is enabled: O plays with AI (depth from the slider)
                    depth = gui.depth_slider.current_val
                    best_move, scores, best_score, num_alternatives = get_best_move_sync(game, depth)
                    if best_move is not None:
                        # Show heatmap before playing the move
                        if gui.ai_visualize:
                            gui.last_ai_scores = scores
                            gui.draw()
                            pygame.time.wait(350)
                            
                        # Apply move
                        game.make_move(*best_move)
                        
                        # Store last AI move info
                        gui.last_ai_move_info = {
                            "move": best_move,
                            "score": best_score,
                            "num_alternatives": num_alternatives
                        }
                        
                        gui.draw()
                        pygame.time.wait(150)
                    else:
                        # Fallback to random move
                        move = random.choice(moves)
                        game.make_move(*move)
                        gui.draw()
                        pygame.time.wait(200)
                else:
                    # AI is not enabled: O plays a random move
                    move = random.choice(moves)
                    game.make_move(*move)
                    gui.draw()
                    pygame.time.wait(200)
                    
        # Reset simulation status when done
        gui.simulation_status = None
        
        # Flush the Pygame event queue to prevent post-calculation click registering
        pygame.event.clear()
        print(f"La partie a été initialisée avec {num_moves} coups.")

    # Assign callbacks
    gui.on_undo = handle_undo
    gui.on_save = handle_save
    gui.on_load = handle_load
    gui.on_restart = handle_restart
    gui.on_random_start = handle_random_start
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
                
                # Store last AI move info
                gui.last_ai_move_info = {
                    "move": best_move,
                    "score": gui.active_ai_thread.best_score,
                    "num_alternatives": gui.active_ai_thread.num_best_alternatives
                }
                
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

            # Handle window resizing
            if event.type == pygame.VIDEORESIZE:
                gui.handle_resize(event.w, event.h)
                continue

            # Handle fullscreen keyboard shortcuts (F11 or Alt+Enter)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11 or (event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT)):
                    gui.toggle_fullscreen()
                    continue

            # 1. Let the depth slider process events (only when panel is open in game screen and settings closed)
            if gui.current_screen == "game" and gui.panel_open and not gui.settings_open:
                if gui.depth_slider.handle_event(event, gui.font_scale):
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
                # Click outside settings modal or panel to close them
                if gui.settings_open:
                    scale = gui.font_scale
                    modal_w = int(350 * scale)
                    modal_h = int(220 * scale)
                    modal_x = (gui.width - modal_w) // 2
                    modal_y = (gui.height - modal_h) // 2
                    mx, my = event.pos
                    if not (modal_x <= mx <= modal_x + modal_w and modal_y <= my <= modal_y + modal_h):
                        gui.close_settings()
                        continue
                elif gui.current_screen == "game" and gui.panel_open:
                    px, py, pw, ph = gui.panel_x, gui.panel_y, gui.panel_width, gui.panel_height
                    mx, my = event.pos
                    if not (px <= mx <= px + pw and py <= my <= py + ph):
                        gui.toggle_panel()
                        continue

                # Do not register clicks if:
                # - Screen is not the game, settings is open, or panel is open
                # - Game is over
                # - It's O's turn and AI is enabled (AI is playing)
                # - AI is currently calculating in the background
                if gui.current_screen != "game" or gui.settings_open or gui.panel_open:
                    continue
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
