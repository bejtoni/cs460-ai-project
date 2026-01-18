"""
Board module for managing the Minesweeper game board state.

This module handles the game board representation, cell states, and board operations.
"""

from dataclasses import dataclass, field
from typing import Optional
import random


@dataclass
class Board:
    """Represents the Minesweeper game board."""
    
    width: int
    height: int
    mine_count: int
    mines: set[tuple[int, int]] = field(default_factory=set)
    revealed: set[tuple[int, int]] = field(default_factory=set)
    flagged: set[tuple[int, int]] = field(default_factory=set)
    numbers: list[list[int]] = field(default_factory=list)
    state: str = "ready"
    seed: Optional[int] = None
    avoid_first_neighbors: bool = True
    
    def __post_init__(self):
        """Initialize numbers grid after dataclass initialization."""
        if not self.numbers:
            self.numbers = [[0 for _ in range(self.width)] for _ in range(self.height)]
    
    def in_bounds(self, r: int, c: int) -> bool:
        """Check if coordinates are within board bounds."""
        return 0 <= r < self.height and 0 <= c < self.width
    
    def neighbors(self, r: int, c: int) -> list[tuple[int, int]]:
        """Get all 8-neighbors of a cell that are in bounds."""
        neighbors_list = []
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if self.in_bounds(nr, nc):
                    neighbors_list.append((nr, nc))
        return neighbors_list
    
    def _place_mines(self, first_click: tuple[int, int]) -> None:
        """Place mines randomly, avoiding first_click and optionally its neighbors."""
        if self.state != "ready":
            return
        
        # Create set of forbidden cells
        forbidden = {first_click}
        if self.avoid_first_neighbors:
            forbidden.update(self.neighbors(*first_click))
        
        # Get all possible mine positions
        all_cells_list = self.all_cells()
        available = [cell for cell in all_cells_list if cell not in forbidden]
        
        # Check if we have enough cells - if not, try fallback
        if len(available) < self.mine_count:
            # Fallback: only avoid first click cell, not neighbors
            forbidden = {first_click}
            available = [cell for cell in all_cells_list if cell not in forbidden]
            
            # If still not enough, raise error
            if len(available) < self.mine_count:
                raise ValueError(f"Not enough available cells for {self.mine_count} mines")
            
            # Store that we had to use fallback (for warning display)
            self.avoid_first_neighbors = False
        
        # Use seed for reproducibility if provided
        rng = random.Random(self.seed) if self.seed is not None else random.Random()
        
        # Randomly select mine positions
        mine_positions = rng.sample(available, self.mine_count)
        self.mines = set(mine_positions)
        
        # Compute numbers after placing mines
        self._compute_numbers()
    
    def _compute_numbers(self) -> None:
        """Compute adjacent mine counts for every cell."""
        # Reset all numbers to 0
        self.numbers = [[0 for _ in range(self.width)] for _ in range(self.height)]
        
        # For each mine, increment count of all neighbors
        for mr, mc in self.mines:
            for nr, nc in self.neighbors(mr, mc):
                self.numbers[nr][nc] += 1
    
    def toggle_flag(self, r: int, c: int) -> None:
        """Toggle flag on a cell. Does nothing if cell is revealed."""
        if not self.in_bounds(r, c):
            return
        if (r, c) in self.revealed:
            return
        
        if (r, c) in self.flagged:
            self.flagged.remove((r, c))
        else:
            self.flagged.add((r, c))
    
    def reveal(self, r: int, c: int) -> None:
        """Reveal a cell and handle game state transitions."""
        # Check bounds
        if not self.in_bounds(r, c):
            return
        
        # Don't reveal if flagged or already revealed
        if (r, c) in self.flagged or (r, c) in self.revealed:
            return
        
        # If ready state, place mines on first click
        if self.state == "ready":
            self._place_mines((r, c))
            self.state = "playing"
        
        # Check if it's a mine
        if (r, c) in self.mines:
            self.state = "lost"
            self.revealed.add((r, c))
            return
        
        # Reveal the cell
        self.revealed.add((r, c))
        
        # If number is 0, flood-fill reveal connected zeros and bordering numbers
        if self.numbers[r][c] == 0:
            self._flood_fill_reveal(r, c)
        
        # Check win condition: all non-mine cells are revealed
        total_cells = self.width * self.height
        if len(self.revealed) == total_cells - self.mine_count:
            self.state = "won"
    
    def _flood_fill_reveal(self, r: int, c: int) -> None:
        """Flood-fill reveal connected region of zeros and bordering numbers."""
        stack = [(r, c)]
        visited = set()
        
        while stack:
            cr, cc = stack.pop()
            
            if (cr, cc) in visited:
                continue
            if not self.in_bounds(cr, cc):
                continue
            if (cr, cc) in self.flagged:
                continue
            if (cr, cc) in self.mines:
                continue
            
            visited.add((cr, cc))
            self.revealed.add((cr, cc))
            
            # If this cell is 0, add neighbors to stack
            if self.numbers[cr][cc] == 0:
                for nr, nc in self.neighbors(cr, cc):
                    if (nr, nc) not in visited and (nr, nc) not in self.revealed:
                        stack.append((nr, nc))
    
    def all_cells(self) -> list[tuple[int, int]]:
        """Return list of all cell coordinates."""
        return [(r, c) for r in range(self.height) for c in range(self.width)]
    
    def is_mine(self, r: int, c: int) -> bool:
        """Check if a cell contains a mine."""
        return (r, c) in self.mines


if __name__ == "__main__":
    # Self-test: create a new board 9x9 with 10 mines and seed 123
    board = Board(width=9, height=9, mine_count=10, seed=123)
    
    # Reveal (0,0) and assert it is not a mine
    board.reveal(0, 0)
    assert not board.is_mine(0, 0), "First click should not be a mine"
    
    # Print summary
    print(f"State: {board.state}")
    print(f"Revealed count: {len(board.revealed)}")
    print(f"Flagged count: {len(board.flagged)}")
    print(f"Mines placed: {len(board.mines)}")
    print(f"First click (0,0) number: {board.numbers[0][0]}")
