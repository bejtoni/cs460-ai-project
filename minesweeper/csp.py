"""
CSP (Constraint Satisfaction Problem) solver module.

This module implements constraint satisfaction problem solving for Minesweeper,
using logical reasoning to determine safe cells and mine locations.
"""

from z3 import Solver, Bool, If, Sum, sat, unsat, unknown
from minesweeper.board import Board


def build_solver(board: Board) -> tuple[Solver, dict[tuple[int, int], any], dict]:
    """
    Build a Z3 solver with constraints from the current board state.
    
    For each hidden and unflagged cell, create a boolean Z3 variable.
    For each revealed cell with a clue, add a constraint that the sum of
    neighboring mine variables equals the clue minus flagged neighbors.
    
    Args:
        board: The game board
    
    Returns:
        tuple of (solver, var_map, meta) where:
            - solver: Z3 Solver instance with constraints
            - var_map: dict mapping (r, c) -> Z3 BoolRef variable
            - meta: dict with constraints_count, variables_count, frontier_cells, inconsistent_local_constraints
    """
    solver = Solver()
    var_map = {}
    constraints_count = 0
    inconsistent_local_constraints = False
    
    # Step 1: Create boolean variables for each hidden and unflagged cell
    for r in range(board.height):
        for c in range(board.width):
            cell = (r, c)
            # Only create variables for hidden, unflagged cells
            if cell not in board.revealed and cell not in board.flagged:
                var_name = f"M_{r}_{c}"
                var_map[cell] = Bool(var_name)
    
    # Step 2: Add constraints from revealed cells
    for r in range(board.height):
        for c in range(board.width):
            cell = (r, c)
            
            # Only process revealed non-mine cells
            if cell not in board.revealed:
                continue
            
            # Skip revealed mines (shouldn't happen in normal play, but handle it)
            if cell in board.mines:
                continue
            
            # Get the clue number for this cell
            clue = board.numbers[r][c]
            
            # Get neighbors
            neighbors = board.neighbors(r, c)
            
            # Count flagged neighbors
            flagged_count = sum(1 for n in neighbors if n in board.flagged)
            
            # Get hidden+unflagged neighbor variables
            unknown_neighbor_vars = []
            for n in neighbors:
                if n not in board.revealed and n not in board.flagged:
                    unknown_neighbor_vars.append(var_map[n])
            
            # The number of mines in unknown neighbors
            target = clue - flagged_count
            
            # Check for local inconsistency
            if target < 0 or target > len(unknown_neighbor_vars):
                inconsistent_local_constraints = True
                # Still add the constraint for completeness
            
            # Add constraint: Sum(U) == target
            if len(unknown_neighbor_vars) > 0:
                # Convert boolean variables to integers (True=1, False=0) and sum
                mine_sum = Sum([If(var, 1, 0) for var in unknown_neighbor_vars])
                constraint = (mine_sum == target)
                solver.add(constraint)
                constraints_count += 1
            else:
                # No unknown neighbors, but we still need to verify consistency
                # If target != 0, it means the constraint is violated
                if target != 0:
                    inconsistent_local_constraints = True
                # Add a trivial constraint that enforces this
                # (0 == target) which will be False if target != 0
                solver.add(0 == target)
                constraints_count += 1
    
    # Build metadata
    meta = {
        "constraints_count": constraints_count,
        "variables_count": len(var_map),
        "frontier_cells": set(var_map.keys()),
        "inconsistent_local_constraints": inconsistent_local_constraints
    }
    
    return solver, var_map, meta


def check_status(board: Board) -> str:
    """
    Check the satisfiability status of the board's CSP constraints.
    
    Args:
        board: The game board
    
    Returns:
        "sat", "unsat", or "unknown"
    """
    solver, var_map, meta = build_solver(board)
    
    # Return early if we detected local inconsistencies
    if meta["inconsistent_local_constraints"]:
        return "unsat"
    
    # Check satisfiability
    result = solver.check()
    
    if result == sat:
        return "sat"
    elif result == unsat:
        return "unsat"
    else:
        return "unknown"


def infer_forced_cells(board: Board, max_vars: int = 400) -> dict:
    """
    Infer forced safe cells and forced mine cells using CSP reasoning.
    
    Algorithm:
    1. Build the base solver with all constraints
    2. For each variable v representing a cell:
       - Test if v must be True (mine): Add v == False and check. If UNSAT, then v must be a mine.
       - Test if v must be False (safe): Add v == True and check. If UNSAT, then v must be safe.
    
    This works because:
    - If adding "v == False" makes the system UNSAT, it means there's no valid solution
      where v is False, so v MUST be True (a mine).
    - If adding "v == True" makes the system UNSAT, it means there's no valid solution
      where v is True, so v MUST be False (safe).
    
    Args:
        board: The game board
        max_vars: Maximum number of variables before skipping inference
    
    Returns:
        dict with:
            - status: "sat", "unsat", or "unknown"
            - forced_safe: set of (r, c) coordinates
            - forced_mines: set of (r, c) coordinates
            - meta: dict with additional information
    """
    # Build base solver
    solver, var_map, meta = build_solver(board)
    
    forced_safe = set()
    forced_mines = set()
    skipped = False
    
    # Check if base solver is satisfiable
    base_status = solver.check()
    
    # Early return if inconsistent
    if meta["inconsistent_local_constraints"]:
        return {
            "status": "unsat",
            "forced_safe": forced_safe,
            "forced_mines": forced_mines,
            "meta": {
                **meta,
                "skipped": False,
                "cells_tested": 0
            }
        }
    
    if base_status == unsat:
        return {
            "status": "unsat",
            "forced_safe": forced_safe,
            "forced_mines": forced_mines,
            "meta": {
                **meta,
                "skipped": False,
                "cells_tested": 0
            }
        }
    elif base_status == unknown:
        return {
            "status": "unknown",
            "forced_safe": forced_safe,
            "forced_mines": forced_mines,
            "meta": {
                **meta,
                "skipped": False,
                "cells_tested": 0
            }
        }
    
    # Check if we should skip due to size
    if len(var_map) > max_vars:
        return {
            "status": "sat",
            "forced_safe": forced_safe,
            "forced_mines": forced_mines,
            "meta": {
                **meta,
                "skipped": True,
                "cells_tested": 0,
                "reason": f"Too many variables ({len(var_map)} > {max_vars})"
            }
        }
    
    # Test each variable to see if it's forced
    cells_tested = 0
    for cell, var in var_map.items():
        cells_tested += 1
        
        # Test if cell must be safe (v == False)
        # Push a new context, add v == True, and check
        # If UNSAT, then v cannot be True, so v must be False (safe)
        solver.push()
        solver.add(var == True)
        if solver.check() == unsat:
            forced_safe.add(cell)
        solver.pop()
        
        # Test if cell must be a mine (v == True)
        # Push a new context, add v == False, and check
        # If UNSAT, then v cannot be False, so v must be True (mine)
        solver.push()
        solver.add(var == False)
        if solver.check() == unsat:
            forced_mines.add(cell)
        solver.pop()
    
    return {
        "status": "sat",
        "forced_safe": forced_safe,
        "forced_mines": forced_mines,
        "meta": {
            **meta,
            "skipped": skipped,
            "cells_tested": cells_tested
        }
    }


# Legacy class for backward compatibility
class CSPSolver:
    """Solves Minesweeper constraints using CSP techniques."""
    
    def __init__(self):
        """Initialize the CSP solver."""
        pass
