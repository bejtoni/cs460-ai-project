"""
Risk and probability calculation module.

This module calculates probabilities and risk assessments for each cell
on the Minesweeper board, generating heatmaps for visualization.
"""

from z3 import sat, Or
from minesweeper.board import Board
from minesweeper.csp import build_solver


def estimate_risk(
    board: Board,
    max_models: int = 200,
    max_vars: int = 300,
    time_limit_ms: int = 800
) -> dict:
    """
    Estimate the probability that each hidden cell contains a mine.
    
    This function enumerates multiple satisfying models (solutions) of the CSP
    and counts how often each cell is a mine across all models. The risk for
    each cell is the proportion of models where it contains a mine.
    
    Algorithm:
    1. Build the base CSP solver and variable map
    2. Set a timeout on the solver to prevent long-running queries
    3. Repeatedly find satisfying models:
       - Check if the constraints are satisfiable
       - Extract the model (variable assignments)
       - Count which variables are True (mines)
       - Add a blocking clause to prevent finding the same model again
    4. Calculate risk = (times cell was mine) / (total models found)
    
    Args:
        board: The game board
        max_models: Maximum number of models to enumerate
        max_vars: Maximum number of variables before skipping risk calculation
        time_limit_ms: Timeout for Z3 solver in milliseconds
    
    Returns:
        dict with:
            - status: "sat", "unsat", "unknown", or "skipped"
            - risk: dict mapping (r, c) -> float (0.0 to 1.0)
            - models_used: int, number of models enumerated
            - meta: dict with variables_count, constraints_count, and other info
    """
    # Build the base solver
    solver, var_map, meta = build_solver(board)
    
    risk = {}
    models_used = 0
    status = "unknown"
    
    # Check if we should skip due to too many variables
    if len(var_map) > max_vars:
        return {
            "status": "skipped",
            "risk": risk,
            "models_used": models_used,
            "meta": {
                **meta,
                "skipped": True,
                "reason": f"Too many variables ({len(var_map)} > {max_vars})"
            }
        }
    
    # If no variables, return early
    if len(var_map) == 0:
        return {
            "status": "sat",
            "risk": risk,
            "models_used": 0,
            "meta": {
                **meta,
                "skipped": False
            }
        }
    
    # Check if system is satisfiable
    if meta["inconsistent_local_constraints"]:
        return {
            "status": "unsat",
            "risk": risk,
            "models_used": models_used,
            "meta": {
                **meta,
                "skipped": False
            }
        }
    
    # Set timeout on solver
    solver.set("timeout", time_limit_ms)
    
    # Initialize counters for each cell
    true_count = {cell: 0 for cell in var_map.keys()}
    
    # Enumerate models
    for _ in range(max_models):
        # Check if satisfiable
        check_result = solver.check()
        
        if check_result != sat:
            status = "unsat" if check_result.r == -1 else "unknown"
            break
        
        status = "sat"
        
        # Get the model
        model = solver.model()
        
        # Extract variable assignments and count True occurrences
        current_assignment = []
        for cell, var in var_map.items():
            # Evaluate the variable in the model
            val = model.evaluate(var, model_completion=True)
            
            # Count if this cell is a mine in this model
            if val:
                true_count[cell] += 1
            
            # Store assignment for blocking clause
            # We need to block this exact assignment
            current_assignment.append((var, val))
        
        models_used += 1
        
        # Add blocking clause to prevent finding this exact model again
        # The clause is: OR(var1 != val1, var2 != val2, ..., varN != valN)
        # This ensures at least one variable has a different value
        blocking_clause = Or([var != val for var, val in current_assignment])
        solver.add(blocking_clause)
    
    # Calculate risk for each cell
    if models_used > 0:
        for cell in var_map.keys():
            risk[cell] = true_count[cell] / models_used
    
    return {
        "status": status,
        "risk": risk,
        "models_used": models_used,
        "meta": {
            **meta,
            "skipped": False,
            "max_models_reached": models_used >= max_models
        }
    }


# Legacy class for backward compatibility
class RiskCalculator:
    """Calculates risk and probability for board cells."""
    
    def __init__(self):
        """Initialize the risk calculator."""
        pass
