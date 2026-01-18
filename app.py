"""
Main entry point for the CSP Minesweeper Streamlit application.
"""

import streamlit as st
import random
from minesweeper.board import Board
from minesweeper.ui import cell_label, cell_style, cell_display, get_risk_color_legend, choose_tile_px
from minesweeper.csp import infer_forced_cells
from minesweeper.risk import estimate_risk

# Page configuration - MUST be first Streamlit call
st.set_page_config(page_title="Minesweeper", page_icon="💣", layout="wide", initial_sidebar_state="expanded")

# Initialize session state
if "board" not in st.session_state:
    st.session_state.board = None
    st.session_state.mode = "reveal"
    st.session_state.last_action = ""
    st.session_state.settings = {
        "width": 9,
        "height": 9,
        "mines": 10,
        "avoid_first_neighbors": True
    }
    st.session_state.analysis = None
    st.session_state.analysis_dirty = True
    st.session_state.show_probabilities = False
    st.session_state.show_percent = False
    st.session_state.max_models = 200
    
    # Create initial board with default settings
    st.session_state.board = Board(
        width=9,
        height=9,
        mine_count=10,
        avoid_first_neighbors=True
    )

# Sidebar controls
st.sidebar.title("⚙️ Game Settings")

# Board dimensions - single number input (used for both width and height)
board_size_input = st.sidebar.number_input(
    "Board Size",
    min_value=5,
    max_value=30,
    value=st.session_state.settings["width"],  # Use width as default (should be same as height)
    step=1,
    help="Enter a single number (5-30). This value will be used for both width and height."
)

# Use the same value for both width and height
width = board_size_input
height = board_size_input

# Avoid first click neighbors
avoid_first_neighbors = st.sidebar.checkbox(
    "Avoid first click neighbors",
    value=st.session_state.settings["avoid_first_neighbors"],
    help="Ensures first click and its 8 neighbors are safe. May fallback for small boards."
)

# Calculate max mines (total cells - 1)
max_mines = width * height - 1

# Additional safety: if avoid_first_neighbors is enabled, account for that
# In worst case (center cell with 8 neighbors), we lose 9 cells
if avoid_first_neighbors:
    safe_max_mines = max(1, width * height - 9)
    if safe_max_mines < max_mines:
        max_mines = safe_max_mines

# Mines count with clamping
# Ensure current value doesn't exceed new max when dimensions change
current_mines_value = st.session_state.settings["mines"]
if current_mines_value > max_mines:
    current_mines_value = max_mines

mines = st.sidebar.number_input(
    "Mines",
    min_value=1,
    max_value=max_mines,
    value=current_mines_value,
    step=1,
    help="Number of mines on the board. Maximum depends on board size and avoid neighbors setting."
)

st.sidebar.divider()

# Mode selection
mode = st.sidebar.radio(
    "Mode",
    options=["reveal", "flag"],
    index=0 if st.session_state.mode == "reveal" else 1,
    format_func=lambda x: "🔍 Reveal" if x == "reveal" else "🚩 Flag"
)
st.session_state.mode = mode

st.sidebar.divider()

# New game button
if st.sidebar.button("🎮 New Game", type="primary", use_container_width=True):
    # Update settings
    st.session_state.settings = {
        "width": width,
        "height": height,
        "mines": mines,
        "avoid_first_neighbors": avoid_first_neighbors
    }
    
    # Create new board
    st.session_state.board = Board(
        width=width,
        height=height,
        mine_count=mines,
        avoid_first_neighbors=avoid_first_neighbors
    )
    st.session_state.last_action = "New game started!"
    st.session_state.analysis = None
    st.session_state.analysis_dirty = True
    st.rerun()

st.sidebar.divider()

# Analysis controls
st.sidebar.subheader("🧠 AI Analysis")

show_probabilities = st.sidebar.checkbox(
    "Show probabilities",
    value=st.session_state.show_probabilities,
    help="Display AI probability heatmap and forced cell indicators."
)
st.session_state.show_probabilities = show_probabilities

show_percent = st.sidebar.checkbox(
    "Show % text",
    value=st.session_state.show_percent,
    disabled=not show_probabilities
)
st.session_state.show_percent = show_percent

max_models = st.sidebar.slider(
    "Max models",
    min_value=50,
    max_value=500,
    value=st.session_state.max_models,
    step=50,
    help="Number of CSP solutions to sample for probability estimation. Higher = more accurate but slower."
)
st.session_state.max_models = max_models

if st.sidebar.button("🔄 Recompute Analysis", use_container_width=True):
    st.session_state.analysis_dirty = True

# Color Legend - always available
with st.sidebar.expander("🎨 Color Legend", expanded=False):
    st.markdown(get_risk_color_legend(), unsafe_allow_html=True)
    st.markdown("""
    **Percentage Display:**
    - Enable "Show % text" to see numeric risk percentages in cells
    - Percentages show the probability that a cell contains a mine
    - 0% = Guaranteed safe, 100% = Guaranteed mine
    """)

st.sidebar.divider()

# CSP Analysis display in sidebar
if st.session_state.show_probabilities and st.session_state.analysis:
    st.sidebar.divider()
    st.sidebar.subheader("📊 Analysis Results")
    
    analysis = st.session_state.analysis
    
    col_a, col_b = st.sidebar.columns(2)
    
    with col_a:
        status = analysis.get('status', 'unknown')
        status_color = {'sat': '🟢', 'unsat': '🔴', 'unknown': '🟡', 'skipped': '⚪'}
        st.metric("Status", f"{status_color.get(status, '❓')} {status.upper()}")
    
    with col_b:
        st.metric("Models", analysis.get('models_used', 0))
    
    # Show forced cells info
    forced_safe_count = len(analysis.get('forced_safe', set()))
    forced_mines_count = len(analysis.get('forced_mines', set()))
    
    if forced_safe_count > 0 or forced_mines_count > 0:
        st.sidebar.write(f"**Forced:** {forced_safe_count} safe, {forced_mines_count} mines")
    
    # Warning for unsat
    if status == 'unsat':
        st.sidebar.error("⚠️ Flags contradict clues!")

# Main content
st.title("💣 Minesweeper with AI Analysis")

board = st.session_state.board

# Compute analysis if needed
if st.session_state.show_probabilities and (st.session_state.analysis is None or st.session_state.analysis_dirty):
    with st.spinner("Computing analysis..."):
        # First get forced cells
        forced_result = infer_forced_cells(board, max_vars=400)
        
        # Then get risk estimates
        risk_result = estimate_risk(
            board,
            max_models=st.session_state.max_models,
            max_vars=300,
            time_limit_ms=1000
        )
        
        # Combine results
        st.session_state.analysis = {
            'status': forced_result.get('status', 'unknown'),
            'forced_safe': forced_result.get('forced_safe', set()),
            'forced_mines': forced_result.get('forced_mines', set()),
            'risk': risk_result.get('risk', {}),
            'models_used': risk_result.get('models_used', 0),
            'meta': {
                **forced_result.get('meta', {}),
                'risk_skipped': risk_result.get('meta', {}).get('skipped', False)
            }
        }
        st.session_state.analysis_dirty = False

# Helper function to get suggested move

# Status display - compact, one line
col1, col2, col3, col4 = st.columns(4)

with col1:
    state_emoji = {
        "ready": "⏸️",
        "playing": "▶️",
        "won": "🎉",
        "lost": "💥"
    }
    st.metric("State", f"{state_emoji.get(board.state, '❓')} {board.state.title()}")

with col2:
    st.metric("Mines", board.mine_count)

with col3:
    st.metric("Flags", len(board.flagged))

with col4:
    remaining = board.mine_count - len(board.flagged)
    st.metric("Remaining", remaining)

# Game over message - moved to top
if board.state == "won":
    st.success("🎉 Congratulations! You won!")
elif board.state == "lost":
    st.error("💥 Game Over! You hit a mine!")

    # Show all mines in compact format
    with st.expander("🔍 Mine locations"):
        mine_locations = sorted(list(board.mines))
        mine_text = "  •  ".join([f"({r},{c})" for r, c in mine_locations])
        st.caption(mine_text)

# Last action - keep compact
if st.session_state.last_action:
    st.caption(st.session_state.last_action)

# Current mode indicator - compact
mode_text = "🔍 Reveal" if mode == "reveal" else "🚩 Flag"
st.caption(f"**Mode:** {mode_text}")

# Calculate tile size using heuristic
tile_px = choose_tile_px(board.width, board.height)
font_px = max(12, int(tile_px * 0.45))
border_radius = min(10, max(6, int(tile_px * 0.15)))

# Inject CSS for compact layout and auto-scaled tiles
st.markdown(f"""
<style>
    /* Reduce top padding */
    .block-container {{
        padding-top: 2rem !important;
        padding-bottom: 1rem !important;
    }}
    
    /* Compact metrics */
    [data-testid="stMetricValue"] {{
        font-size: 1.2rem !important;
    }}
    
    /* Tile styling */
    .minesweeper-cell {{
        width: {tile_px}px;
        height: {tile_px}px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: {font_px}px;
        font-weight: bold;
        border: 1px solid #666;
        border-radius: {border_radius}px;
        cursor: pointer;
        user-select: none;
        margin: 0;
        padding: 0;
        box-sizing: border-box;
        transition: transform 0.1s;
        position: relative;  /* Create positioning context */
    }}
    
    .minesweeper-cell:hover {{
        transform: scale(1.05);
        filter: brightness(1.1);
    }}
    
    /* Tighter grid layout - create positioning context ONLY for board tiles */
    .stHorizontalBlock .stColumn:has(.minesweeper-cell) {{
        position: relative !important;  /* Create positioning context for absolute children */
        padding: 1px !important;
        min-width: {tile_px + 2}px !important;
        max-width: {tile_px + 2}px !important;
    }}
    
    /* Hide the interaction button but keep it clickable - ONLY for board cells */
    /* Use absolute positioning to overlay button exactly over the cell */
    /* Very specific selectors with !important to override Streamlit defaults */
    .stHorizontalBlock .stColumn .stButton {{
        position: absolute !important;
        top: 1px !important;  /* Match column padding and cell position */
        left: 1px !important;  /* Match column padding and cell position */
        width: {tile_px}px !important;
        height: {tile_px}px !important;
        margin-top: -47px !important;  /* Move up to overlap cell */
        padding: 0 !important;
        z-index: 10 !important;
    }}
    
    /* Fix cell container margin that pushes button down */
    .stHorizontalBlock .stColumn .stElementContainer {{
        margin-bottom: 0 !important;
    }}
    
    .stHorizontalBlock .stColumn .stButton button {{
        width: 100% !important;
        height: 100% !important;
        padding: 0 !important;
        margin: 0 !important;
        opacity: 0 !important;  /* Invisible but clickable */
        cursor: pointer !important;
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        box-sizing: border-box !important;
    }}
    
    [data-testid="stHorizontalBlock"] {{
        gap: 0 !important;
        flex-wrap: nowrap !important;
    }}
</style>
""", unsafe_allow_html=True)

# Get analysis for rendering
analysis = st.session_state.analysis if st.session_state.show_probabilities else None

# Render the game board - single element per cell
for r in range(board.height):
    cols = st.columns(board.width)
    
    for c in range(board.width):
        with cols[c]:
            # Get cell styling and display
            style = cell_style(board, r, c, analysis)
            display_text = cell_display(board, r, c, analysis, st.session_state.show_percent)
            
            # Create unique key for button
            key = f"cell_{r}_{c}"
            
            # Create a single styled clickable div
            cell_html = f"""
            <div class="minesweeper-cell" 
                 style="background-color: {style['background']}; color: {style['color']};"
                 id="{key}">
                {display_text}
            </div>
            """
            st.markdown(cell_html, unsafe_allow_html=True)
            
            # Invisible button for interaction
            cell = (r, c)
            if st.button(
                " ",
                key=key,
                disabled=(board.state in ["won", "lost"]),
                use_container_width=True
            ):
                # Handle click based on mode
                if mode == "reveal":
                    # Store initial avoid setting to detect fallback
                    initial_avoid = board.avoid_first_neighbors
                    
                    board.reveal(r, c)
                    st.session_state.last_action = f"Revealed ({r}, {c})"
                    st.session_state.analysis_dirty = True
                    
                    # Check if fallback occurred
                    if initial_avoid and not board.avoid_first_neighbors and board.state == "playing":
                        st.session_state.last_action += " ⚠️ (Neighbor avoidance disabled)"
                    
                    # Check game over
                    if board.state == "won":
                        st.session_state.last_action = "🎉 You won!"
                    elif board.state == "lost":
                        st.session_state.last_action = f"💥 Mine at ({r}, {c})"
                
                elif mode == "flag":
                    board.toggle_flag(r, c)
                    st.session_state.analysis_dirty = True
                    if cell in board.flagged:
                        st.session_state.last_action = f"🚩 Flagged ({r}, {c})"
                    else:
                        st.session_state.last_action = f"Unflagged ({r}, {c})"
                
                st.rerun()

# Compact footer
st.divider()
footer_text = f"Board: {board.width}×{board.height} | Mines: {board.mine_count} | Revealed: {len(board.revealed)}/{board.width * board.height - board.mine_count}"
st.caption(footer_text)
