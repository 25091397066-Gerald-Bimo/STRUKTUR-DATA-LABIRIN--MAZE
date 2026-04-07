import pygame
import sys
import time
from collections import deque

# ─────────────────────────────────────────────
#  MAZE  (# = wall, S = start, E = exit)
# ─────────────────────────────────────────────
RAW_MAZE = [
    "####################",
    "#S  #     #        #",
    "# ## # ## # ##### ##",
    "# #  #  # #     #  #",
    "# # ## ## ##### # ##",
    "#   #  #     #  #  #",
    "### # ### ## # ### #",
    "#   #   # #  #   # #",
    "# ### # # # ### # ##",
    "# #   # # #   # #  #",
    "# # ### # ### # ## #",
    "#   #   #   # #    #",
    "# ### ####### # ## #",
    "#   #         #  # #",
    "### ########### # ##",
    "#   #       #   #  #",
    "# ### ##### # ###  #",
    "#     #     #   #  #",
    "####### ######### ##",
    "#                 E#",
    "####################",
]

# ─────────────────────────────────────────────
#  COLORS  (dark-navy theme like the PDF)
# ─────────────────────────────────────────────
C_BG        = (15,  25,  50)   # outer background
C_WALL      = (20,  35,  70)   # wall cells
C_OPEN      = (240, 244, 250)  # passable cells
C_START     = ( 29, 158, 117)  # green  – start
C_END       = (229, 160,  32)  # amber  – exit
C_VISITED   = (181, 212, 244)  # light blue – BFS frontier
C_PATH      = ( 93, 202, 165)  # teal – final path
C_CURRENT   = ( 55, 138, 221)  # blue – current node
C_TEXT_DARK = (255, 255, 255)
C_TEXT_GREY = (140, 160, 190)
C_PANEL_BG  = ( 22,  38,  75)
C_BTN_HOVER = ( 40,  60, 110)
C_BTN       = ( 30,  48,  90)

ALGO_OPTIONS = ["BFS  (shortest path)", "DFS  (depth-first)"]
SPEED_LABELS = ["Slow", "Normal", "Fast", "Turbo"]
SPEED_DELAYS = [0.04, 0.012, 0.003, 0.0]

ROWS = len(RAW_MAZE)
COLS = len(RAW_MAZE[0])
CELL = 28          # pixels per cell
PANEL_W = 220      # right-side control panel
WIN_W   = COLS * CELL + PANEL_W
WIN_H   = ROWS * CELL + 40   # +40 for bottom status bar


# ─────────────────────────────────────────────
#  PARSE MAZE
# ─────────────────────────────────────────────
def parse_maze():
    grid = []
    start = end = None
    for r, row in enumerate(RAW_MAZE):
        line = list(row.ljust(COLS, "#"))
        grid.append(line)
        for c, ch in enumerate(line):
            if ch == "S":
                start = (r, c)
            elif ch == "E":
                end = (r, c)
    return grid, start, end


# ─────────────────────────────────────────────
#  SOLVERS
# ─────────────────────────────────────────────
DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]

def bfs_steps(grid, start, end):
    """Yield (visited_set, current_node) steps, then final path."""
    visited = {start}
    prev = {start: None}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        yield visited.copy(), cur, None
        if cur == end:
            break
        r, c = cur
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            nk = (nr, nc)
            if 0 <= nr < ROWS and 0 <= nc < COLS \
               and nk not in visited and grid[nr][nc] != "#":
                visited.add(nk)
                prev[nk] = cur
                queue.append(nk)
    # reconstruct path
    path = []
    node = end
    while node:
        path.append(node)
        node = prev.get(node)
    yield visited, None, set(path)


def dfs_steps(grid, start, end):
    visited = set()
    prev = {start: None}
    stack = [start]
    while stack:
        cur = stack.pop()
        if cur in visited:
            continue
        visited.add(cur)
        yield visited.copy(), cur, None
        if cur == end:
            break
        r, c = cur
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            nk = (nr, nc)
            if 0 <= nr < ROWS and 0 <= nc < COLS \
               and nk not in visited and grid[nr][nc] != "#":
                if nk not in prev:
                    prev[nk] = cur
                stack.append(nk)
    path = []
    node = end
    while node:
        path.append(node)
        node = prev.get(node)
    yield visited, None, set(path)


# ─────────────────────────────────────────────
#  DRAWING HELPERS
# ─────────────────────────────────────────────
def draw_cell(surf, r, c, color):
    rect = pygame.Rect(c * CELL, r * CELL, CELL, CELL)
    pygame.draw.rect(surf, color, rect)
    pygame.draw.rect(surf, C_WALL, rect, 1)


def draw_maze(surf, grid, visited, current, path):
    for r in range(ROWS):
        for c in range(COLS):
            ch = grid[r][c]
            pos = (r, c)
            if ch == "#":
                col = C_WALL
            elif path and pos in path:
                col = C_PATH
            elif current and pos == current:
                col = C_CURRENT
            elif visited and pos in visited:
                col = C_VISITED
            else:
                col = C_OPEN
            draw_cell(surf, r, c, col)

    # draw S / E labels on top
    font_small = pygame.font.SysFont("consolas", int(CELL * 0.55), bold=True)
    for r in range(ROWS):
        for c in range(COLS):
            ch = grid[r][c]
            if ch in ("S", "E"):
                lbl = font_small.render(ch, True, C_TEXT_DARK)
                x = c * CELL + (CELL - lbl.get_width()) // 2
                y = r * CELL + (CELL - lbl.get_height()) // 2
                surf.blit(lbl, (x, y))


def draw_panel(surf, font, font_sm, algo_idx, speed_idx, state,
               steps_done, total_est, hover_btn):
    px = COLS * CELL
    panel = pygame.Rect(px, 0, PANEL_W, WIN_H - 40)
    pygame.draw.rect(surf, C_PANEL_BG, panel)
    pygame.draw.line(surf, C_WALL, (px, 0), (px, WIN_H - 40), 2)

    y = 18
    title = font.render("Maze Solver", True, C_TEXT_DARK)
    surf.blit(title, (px + (PANEL_W - title.get_width()) // 2, y))
    y += 36

    # ── Algorithm ──
    lbl = font_sm.render("Algorithm", True, C_TEXT_GREY)
    surf.blit(lbl, (px + 12, y)); y += 20
    for i, name in enumerate(ALGO_OPTIONS):
        rect = pygame.Rect(px + 12, y, PANEL_W - 24, 30)
        bg = C_START if i == algo_idx else (C_BTN_HOVER if hover_btn == ("algo", i) else C_BTN)
        pygame.draw.rect(surf, bg, rect, border_radius=6)
        txt = font_sm.render(name, True, C_TEXT_DARK)
        surf.blit(txt, (rect.x + 8, rect.y + (30 - txt.get_height()) // 2))
        y += 34
    y += 8

    # ── Speed ──
    lbl = font_sm.render("Speed", True, C_TEXT_GREY)
    surf.blit(lbl, (px + 12, y)); y += 20
    cell_w = (PANEL_W - 24) // len(SPEED_LABELS)
    for i, name in enumerate(SPEED_LABELS):
        rect = pygame.Rect(px + 12 + i * cell_w, y, cell_w - 3, 28)
        bg = C_END if i == speed_idx else (C_BTN_HOVER if hover_btn == ("speed", i) else C_BTN)
        pygame.draw.rect(surf, bg, rect, border_radius=5)
        txt = font_sm.render(name, True, C_TEXT_DARK)
        surf.blit(txt, (rect.x + (cell_w - 3 - txt.get_width()) // 2,
                        rect.y + (28 - txt.get_height()) // 2))
    y += 36

    # ── Buttons ──
    y += 6
    actions = [("▶️  Start", "start"), ("⏸  Pause", "pause"), ("↺  Reset", "reset")]
    if state == "running":
        actions = [("⏸  Pause", "pause"), ("↺  Reset", "reset")]
    elif state == "paused":
        actions = [("▶️  Resume", "start"), ("↺  Reset", "reset")]
    elif state == "done":
        actions = [("↺  Reset", "reset")]

    btn_rects = {}
    for label, key in actions:
        rect = pygame.Rect(px + 12, y, PANEL_W - 24, 34)
        accent = C_START if key == "start" else (
                 (200, 80, 80) if key == "reset" else C_BTN)
        bg = accent if hover_btn == ("action", key) else C_BTN
        pygame.draw.rect(surf, bg, rect, border_radius=7)
        txt = font_sm.render(label, True, C_TEXT_DARK)
        surf.blit(txt, (rect.x + (rect.w - txt.get_width()) // 2,
                        rect.y + (34 - txt.get_height()) // 2))
        btn_rects[key] = rect
        y += 38

    # ── Progress ──
    y += 10
    lbl = font_sm.render("Progress", True, C_TEXT_GREY)
    surf.blit(lbl, (px + 12, y)); y += 20
    bar_rect = pygame.Rect(px + 12, y, PANEL_W - 24, 10)
    pygame.draw.rect(surf, C_BTN, bar_rect, border_radius=5)
    pct = min(steps_done / max(total_est, 1), 1.0)
    filled = pygame.Rect(px + 12, y, int((PANEL_W - 24) * pct), 10)
    pygame.draw.rect(surf, C_CURRENT, filled, border_radius=5)
    y += 18
    pct_txt = font_sm.render(f"{int(pct*100)}%  ({steps_done} steps)", True, C_TEXT_GREY)
    surf.blit(pct_txt, (px + 12, y))
    y += 28

    # ── Legend ──
    y += 6
    lbl = font_sm.render("Legend", True, C_TEXT_GREY)
    surf.blit(lbl, (px + 12, y)); y += 18
    legend = [
        (C_START,   "Start (S)"),
        (C_END,     "Exit (E)"),
        (C_CURRENT, "Current node"),
        (C_VISITED, "Explored"),
        (C_PATH,    "Final path"),
        (C_WALL,    "Wall"),
    ]
    for color, name in legend:
        pygame.draw.rect(surf, color, (px + 12, y + 3, 14, 14), border_radius=3)
        txt = font_sm.render(name, True, C_TEXT_GREY)
        surf.blit(txt, (px + 32, y))
        y += 20

    return btn_rects


def draw_status(surf, font_sm, state, algo_idx):
    bar = pygame.Rect(0, WIN_H - 40, WIN_W, 40)
    pygame.draw.rect(surf, C_PANEL_BG, bar)
    pygame.draw.line(surf, C_WALL, (0, WIN_H - 40), (WIN_W, WIN_H - 40), 1)
    msgs = {
        "idle":    "Press ▶️ Start to begin solving.",
        "running": f"Solving with {ALGO_OPTIONS[algo_idx].strip()} …",
        "paused":  "Paused – press ▶️ Resume to continue.",
        "done":    "✓  Path found!  Press ↺ Reset to try again.",
    }
    msg = font_sm.render(msgs.get(state, ""), True, C_TEXT_GREY)
    surf.blit(msg, (14, WIN_H - 40 + (40 - msg.get_height()) // 2))


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
def main():
    pygame.init()
    pygame.display.set_caption("Maze Solver – BFS / DFS")
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    clock = pygame.time.Clock()

    try:
        font    = pygame.font.SysFont("consolas", 17, bold=True)
        font_sm = pygame.font.SysFont("consolas", 13)
    except Exception:
        font    = pygame.font.SysFont(None, 18, bold=True)
        font_sm = pygame.font.SysFont(None, 14)

    grid, start, end = parse_maze()

    # state
    algo_idx   = 0
    speed_idx  = 1
    state      = "idle"      # idle | running | paused | done
    generator  = None
    visited    = set()
    current    = None
    path       = None
    steps_done = 0
    total_est  = ROWS * COLS
    last_step  = 0.0
    hover_btn  = None
    btn_rects  = {}

    running = True
    while running:
        now = time.time()

        # ── Events ──
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break

            if event.type == pygame.MOUSEMOTION:
                mx, my = event.pos
                hover_btn = None
                for key, rect in btn_rects.items():
                    if rect.collidepoint(mx, my):
                        hover_btn = ("action", key)
                px = COLS * CELL
                if px <= mx < px + PANEL_W:
                    # algo buttons (rough y bands)
                    for i in range(len(ALGO_OPTIONS)):
                        r = pygame.Rect(px + 12, 76 + i * 34, PANEL_W - 24, 30)
                        if r.collidepoint(mx, my):
                            hover_btn = ("algo", i)
                    # speed buttons
                    cw = (PANEL_W - 24) // len(SPEED_LABELS)
                    for i in range(len(SPEED_LABELS)):
                        r = pygame.Rect(px + 12 + i * cw, 178, cw - 3, 28)
                        if r.collidepoint(mx, my):
                            hover_btn = ("speed", i)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                px = COLS * CELL
                # algo select
                for i in range(len(ALGO_OPTIONS)):
                    r = pygame.Rect(px + 12, 76 + i * 34, PANEL_W - 24, 30)
                    if r.collidepoint(mx, my) and state == "idle":
                        algo_idx = i
                # speed select
                cw = (PANEL_W - 24) // len(SPEED_LABELS)
                for i in range(len(SPEED_LABELS)):
                    r = pygame.Rect(px + 12 + i * cw, 178, cw - 3, 28)
                    if r.collidepoint(mx, my):
                        speed_idx = i
                # action buttons
                for key, rect in btn_rects.items():
                    if rect.collidepoint(mx, my):
                        if key in ("start",) and state in ("idle", "paused"):
                            if state == "idle":
                                gen_fn = bfs_steps if algo_idx == 0 else dfs_steps
                                generator = gen_fn(grid, start, end)
                                visited = set()
                                current = None
                                path = None
                                steps_done = 0
                            state = "running"
                            last_step = now
                        elif key == "pause" and state == "running":
                            state = "paused"
                        elif key == "reset":
                            state = "idle"
                            generator = None
                            visited = set()
                            current = None
                            path = None
                            steps_done = 0

        # ── Advance solver ──
        if state == "running" and generator:
            delay = SPEED_DELAYS[speed_idx]
            while now - last_step >= delay or delay == 0.0:
                try:
                    vis, cur, pth = next(generator)
                    visited  = vis
                    current  = cur
                    steps_done += 1
                    if pth is not None:
                        path    = pth
                        current = None
                        state   = "done"
                        break
                except StopIteration:
                    state = "done"
                    break
                last_step = now
                if delay > 0:
                    break

        # ── Draw ──
        screen.fill(C_BG)
        draw_maze(screen, grid, visited, current, path)
        btn_rects = draw_panel(screen, font, font_sm,
                               algo_idx, speed_idx, state,
                               steps_done, total_est, hover_btn)
        draw_status(screen, font_sm, state, algo_idx)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
