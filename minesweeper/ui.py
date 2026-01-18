"""
UI components module for Streamlit interface.

This module provides UI components and visualization functions for
displaying the Minesweeper board, heatmaps, and game controls.
"""

from minesweeper.board import Board


def choose_tile_px(width: int, height: int) -> int:
    """
    Auto-scale tile size based on board dimensions using heuristic thresholds.
    
    Args:
        width: Board width
        height: Board height
    
    Returns:
        Tile size in pixels
    """
    max_dim = max(width, height)
    
    if max_dim <= 10:
        return 46
    elif max_dim <= 16:
        return 38
    elif max_dim <= 22:
        return 30
    else:
        return 24


def cell_label(board: Board, r: int, c: int) -> str:
    """
    Return the display label for a cell at position (r, c).
    
    Args:
        board: The game board
        r: Row index
        c: Column index
    
    Returns:
        String to display in the cell button
    """
    cell = (r, c)
    
    # If revealed
    if cell in board.revealed:
        if cell in board.mines:
            return "💣"
        # Show number or empty string for 0
        num = board.numbers[r][c]
        return str(num) if num > 0 else ""
    
    # Not revealed
    if cell in board.flagged:
        return "🚩"
    
    # Unrevealed, unflagged
    return "■"


def cell_style(board: Board, r: int, c: int, analysis: dict = None) -> dict:
    """
    Get styling for a cell based on board state and analysis.
    
    Args:
        board: The game board
        r: Row index
        c: Column index
        analysis: Optional analysis results with forced_safe, forced_mines, risk
    
    Returns:
        dict with 'background' and 'color' CSS color values
    """
    cell = (r, c)
    
    # Default styles
    style = {
        'background': '#d0d0d0',
        'color': '#000000'
    }
    
    # Revealed cells
    if cell in board.revealed:
        if cell in board.mines:
            # Revealed mine
            style['background'] = '#ff4444'
            style['color'] = '#000000'
        else:
            # Revealed safe cell
            num = board.numbers[r][c]
            if num == 0:
                style['background'] = '#e8e8e8'
            else:
                style['background'] = '#f5f5f5'
            
            # Number colors
            num_colors = {
                1: '#0000ff',
                2: '#008000',
                3: '#ff0000',
                4: '#000080',
                5: '#800000',
                6: '#008080',
                7: '#000000',
                8: '#808080'
            }
            style['color'] = num_colors.get(num, '#000000')
        
        return style
    
    # Flagged cells
    if cell in board.flagged:
        style['background'] = '#ffaa00'
        style['color'] = '#000000'
        return style
    
    # Hidden cells with analysis
    if analysis:
        forced_safe = analysis.get('forced_safe', set())
        forced_mines = analysis.get('forced_mines', set())
        risk = analysis.get('risk', {})
        
        if cell in forced_mines:
            # Forced mine - dark red
            style['background'] = '#cc0000'
            style['color'] = '#ffffff'
        elif cell in forced_safe:
            # Forced safe - bright green
            style['background'] = '#00cc00'
            style['color'] = '#000000'
        elif cell in risk:
            # Color based on risk probability
            prob = risk[cell]
            # Gradient from green (low risk) to red (high risk)
            # Low risk (0.0) = green #00ff00
            # Medium risk (0.5) = yellow #ffff00
            # High risk (1.0) = red #ff0000
            
            if prob <= 0.5:
                # Green to yellow
                ratio = prob * 2  # 0.0 to 1.0
                r_val = int(255 * ratio)
                g_val = 255
                b_val = 0
            else:
                # Yellow to red
                ratio = (prob - 0.5) * 2  # 0.0 to 1.0
                r_val = 255
                g_val = int(255 * (1 - ratio))
                b_val = 0
            
            style['background'] = f'#{r_val:02x}{g_val:02x}{b_val:02x}'
            
            # Text color: dark for light backgrounds, light for dark backgrounds
            if prob > 0.5:
                style['color'] = '#ffffff'
            else:
                style['color'] = '#000000'
        else:
            # No analysis data - default hidden style
            style['background'] = '#c0c0c0'
            style['color'] = '#000000'
    else:
        # No analysis - default hidden style
        style['background'] = '#c0c0c0'
        style['color'] = '#000000'
    
    return style


def cell_display(board: Board, r: int, c: int, analysis: dict = None, show_percent: bool = False) -> str:
    """
    Get display text for a cell.
    
    Args:
        board: The game board
        r: Row index
        c: Column index
        analysis: Optional analysis results
        show_percent: Whether to show percentage for risk values
    
    Returns:
        String to display in the cell
    """
    cell = (r, c)
    
    # Revealed cells - use standard label
    if cell in board.revealed:
        if cell in board.mines:
            return "💣"
        num = board.numbers[r][c]
        return str(num) if num > 0 else "·"
    
    # Flagged cells
    if cell in board.flagged:
        return "🚩"
    
    # Hidden cells with analysis
    if analysis:
        forced_safe = analysis.get('forced_safe', set())
        forced_mines = analysis.get('forced_mines', set())
        risk = analysis.get('risk', {})
        
        if cell in forced_mines:
            return "💣"
        elif cell in forced_safe:
            return "✓"
        elif cell in risk and show_percent:
            prob = risk[cell]
            return f"{prob*100:.0f}%"
        else:
            return "■"
    
    # Default hidden
    return "■"


def get_risk_color_legend() -> str:
    """
    Get HTML for risk color legend.
    
    Returns:
        HTML string for legend
    """
    return """
    <div style="margin: 10px 0; padding: 10px; background: #f0f0f0; border-radius: 5px;">
        <b>Risk Color Legend:</b><br/>
        <span style="background: #00cc00; padding: 2px 8px; margin: 2px; border-radius: 3px;">Forced Safe</span>
        <span style="background: #00ff00; padding: 2px 8px; margin: 2px; border-radius: 3px;">Low Risk</span>
        <span style="background: #ffff00; padding: 2px 8px; margin: 2px; border-radius: 3px;">Medium Risk</span>
        <span style="background: #ff8800; padding: 2px 8px; margin: 2px; border-radius: 3px;">High Risk</span>
        <span style="background: #cc0000; color: white; padding: 2px 8px; margin: 2px; border-radius: 3px;">Forced Mine</span>
    </div>
    """
