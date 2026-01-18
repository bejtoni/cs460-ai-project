# CSP Minesweeper 💣

An intelligent Minesweeper game implementation using **Constraint Satisfaction Problem (CSP)** reasoning and **probability heatmaps** to assist players with AI-powered analysis.

## 🚀 Quick Start

### Setup (Windows PowerShell)

```powershell
# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run app.py
```

### Setup (Linux/macOS)

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run app.py
```

## 🎮 How to Play

### Basic Controls

1. **Reveal Mode** 🔍: Click cells to reveal them
2. **Flag Mode** 🚩: Click cells to mark/unmark as mines
3. **New Game**: Start a fresh board with current settings

### Game Settings

- **Board Size**: 5×5 to 30×30 grid
- **Mine Count**: Adjustable based on board size
- **Seed**: Optional for reproducible boards
- **Avoid First Neighbors**: Ensures first click is safe (with 8 neighbors)


### AI Features

- **Show Probabilities**: Display color-coded risk heatmap
- **Show % Text**: Show numeric percentages in cells
- **Max Models**: Control accuracy vs. speed (50-500 samples)
- **Recompute Analysis**: Update probability calculations after board changes

## 🧠 How It Works

### CSP (Constraint Satisfaction Problem) Approach

The AI uses the **Z3 theorem prover** to analyze the Minesweeper board as a constraint satisfaction problem:

#### 1. **Variable Creation**
- Each hidden, unflagged cell becomes a boolean variable `M_r_c`
- `True` means the cell contains a mine
- `False` means the cell is safe

#### 2. **Constraint Generation**
For each revealed cell with clue number `k`:
- Count flagged neighbors: `F`
- Get hidden unflagged neighbors: `U` (as Z3 variables)
- Add constraint: `Sum(U) == k - F`

**Example:**
```
Cell (1,1) shows "2" and has 1 flagged neighbor
→ Remaining 7 hidden neighbors must contain exactly 1 mine
→ Z3 constraint: M_0_0 + M_0_1 + M_0_2 + ... == 1
```

#### 3. **Forced Cell Inference**
Uses logical deduction to find cells that are **definitely** safe or mines:

- **Test if cell MUST be safe**: Add constraint `cell == True` (mine). If UNSAT, cell must be safe.
- **Test if cell MUST be mine**: Add constraint `cell == False` (safe). If UNSAT, cell must be mine.

This uses Z3's `push()`/`pop()` operations for efficient backtracking.

### Risk Probability Estimation

The risk values are computed by **model enumeration**:

#### Algorithm
1. Build the CSP solver with all constraints
2. Set a timeout (default 800ms) to prevent long queries
3. Repeatedly find satisfying models:
   - Check if constraints are satisfiable
   - Extract variable assignments (which cells are mines)
   - Count how often each cell is a mine
   - Add **blocking clause** to prevent finding the same solution
   - Stop after `max_models` or timeout
4. Calculate: `Risk(cell) = (times mine) / (total models)`

#### Interpretation
- **0%**: Never a mine in any valid solution → **Forced Safe**
- **100%**: Always a mine in every valid solution → **Forced Mine**
- **20%**: In 20% of valid solutions, this cell is a mine
- **50%**: Highly uncertain - equally likely to be mine or safe

#### Why Sampling?
- Enumerating ALL solutions is computationally infeasible
- Sampling provides good approximation efficiently
- More models = more accurate but slower
- Timeout prevents the solver from hanging

### Color Scheme

The probability heatmap uses an intuitive color gradient:

| Risk Level | Color | Hex Code | Meaning |
|------------|-------|----------|---------|
| Forced Safe | 🟢 Bright Green | #00cc00 | 0% - Guaranteed safe |
| Low Risk | 🟢 Green | #00ff00 | 0-25% - Probably safe |
| Medium Risk | 🟡 Yellow | #ffff00 | 40-60% - Uncertain |
| High Risk | 🟠 Orange/Red | #ff8800 | 75-95% - Probably mine |
| Forced Mine | 🔴 Dark Red | #cc0000 | 100% - Guaranteed mine |


## 🎯 Demo Instructions

### Example 1: Basic Manual Play

1. Start the app with default 9×9 board, 10 mines
2. Click any cell to make first move (guaranteed safe)
3. Use revealed numbers to deduce mine locations
4. Right-click or use Flag mode to mark suspected mines
5. Continue until you win (all safe cells revealed) or lose (hit a mine)

### Example 2: Using AI Analysis

1. Check "Show probabilities" in the sidebar
2. Click "Recompute Analysis" to see the heatmap
3. Green cells are safe, red cells are dangerous
4. Use the color guide to make informed decisions
5. Watch as the AI highlights forced moves


### Example 3: Testing AI Analysis

1. Create a large board (20×20) with many mines (60+)
2. Reveal a few cells manually
3. Enable probabilities and increase "Max models" to 500
4. Compare computation time vs. accuracy
5. Notice when the solver skips due to complexity


## ⚙️ Technical Details

### Dependencies

- **streamlit**: Web application framework
- **z3-solver**: Microsoft's Z3 theorem prover
- **numpy**: Numerical computations
- **Python 3.8+**: Modern Python features

### Performance Considerations

- **Analysis Caching**: Only recomputes when board changes
- **Variable Limits**: Skips analysis if >300-400 variables
- **Timeouts**: Prevents Z3 from hanging on complex boards
- **Smart Recomputation**: Dirty flag system prevents redundant work

### Limitations

- **Complexity**: Large boards (>20×20) may be slow
- **Sampling Bias**: Risk estimates are approximations
- **Global Constraints**: Doesn't use total mine count constraint yet
- **Corner Cases**: May not handle all edge cases optimally

## 🐛 Troubleshooting

### Issue: "Not enough available cells for X mines"

**Solution**: Board is too small with neighbor avoidance enabled. Reduce mine count or disable "Avoid first click neighbors".

### Issue: Analysis shows "UNSAT"

**Solution**: Your flags contradict the revealed numbers. Remove incorrect flags.

### Issue: Probabilities not showing

**Solution**: Check "Show probabilities" is enabled and click "Recompute Analysis".

### Issue: App is slow

**Solution**: Reduce board size, lower mine count, or decrease "Max models" slider.

