# TTA Class Files

Session files for TTA classes (Python scripts, Jupyter notebooks and C++), plus external classes, competitions and holiday camps.

## 📁 Repository Structure

```
├── 2024 Classes/
├── 2025 Classes/
│   ├── 2025 Term 1/ … 2025 Term 4/
│   └── Competition Class/
├── 2026 Classes/
│   └── 2026 Term 1/ … 2026 Term 4/
├── 2027 Classes/
├── Competitions/
├── External Classes/
└── Holiday Camps/
```

## 🔍 Finding Your Class Files

### Regular Classes

Open the folder for the year and term, then your class folder:

```
L[class code]T[term] - [day]
```

- **Class code**: the digits after `L`. The first digit is the level (e.g. `L4309` = Level 4, `L5308` = Level 5). Older 2024–2025 folders use `L03xx` for Level 3.
- **Term**: `T1`–`T4` shows how many terms the class has been at its current level, **not** the calendar term. After `T4` the class moves up a level and restarts at `T1` (e.g. `L4309T4` in 2026 Term 2 became `L5309T1` in 2026 Term 3).
- **Day**: the day the class meets (Sat, Sun or Tues).

**Example:** `2026 Classes/2026 Term 4/L5309T2 - Tues` → Level 5, Tuesday class, 2nd term at Level 5.

**Calendar terms (folder names):**
| Term | Period |
|------|--------|
| Term 1 | Jan – Mar |
| Term 2 | Mar – May |
| Term 3 | Jul – Sep |
| Term 4 | Sep – Nov |

### Competitions

- **AIMS 2026**: cube detection (capture, augment, train, inference) and line-following code
- **WRG**: competition notebook and backups

### Holiday Camps

- **Basic Python**: introductory Python programme
- **Advanced Algorithms**: advanced programme

### External Classes

Classes run outside of TTA:
- **NTU**: term 1 and term 2
- **St. Andrew's Python**: OpenCV basics, face recognition, gesture recognition, CNNs
- **YIJC**
- **Bendemeer Sec**

## 📝 Notes

- **File types:** `.py`, `.ipynb`, and `.cpp` (competition classes).
- **uv projects:** folders with a `pyproject.toml`. Inside one, run `uv sync`, then `uv run <file>.py`.
