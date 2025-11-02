"""
side_by_side_sort_visualizer.py

Simultaneous side-by-side visualization (single window) of:
- Bubble Sort
- Selection Sort
- Insertion Sort

Fixed array (shared initial array) so comparison is fair.
Requirements: Python 3.8+, numpy, matplotlib
Run: python side_by_side_sort_visualizer.py
"""

import copy
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# ---------------------------
# Fixed initial array (change values here if you want)
# ---------------------------
FIXED_ARRAY = [64, 34, 25, 12, 22, 11, 90, 45, 76, 55]

# ---------------------------
# Sorting algorithm generators
# Each yields (array_state, highlight_indices, counts_dict)
# counts_dict = {"comparisons": int, "swaps": int}
# ---------------------------

def bubble_sort_gen(arr):
    a = arr.copy()
    n = len(a)
    comps = swaps = 0
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            comps += 1
            yield a, (j, j+1), {"comparisons": comps, "swaps": swaps}
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
                swaps += 1
                swapped = True
                yield a, (j, j+1), {"comparisons": comps, "swaps": swaps}
        if not swapped:
            break
    yield a, (), {"comparisons": comps, "swaps": swaps}

def selection_sort_gen(arr):
    a = arr.copy()
    n = len(a)
    comps = swaps = 0
    for i in range(n):
        min_idx = i
        for j in range(i+1, n):
            comps += 1
            yield a, (min_idx, j), {"comparisons": comps, "swaps": swaps}
            if a[j] < a[min_idx]:
                min_idx = j
                yield a, (i, min_idx), {"comparisons": comps, "swaps": swaps}
        if min_idx != i:
            a[i], a[min_idx] = a[min_idx], a[i]
            swaps += 1
            yield a, (i, min_idx), {"comparisons": comps, "swaps": swaps}
    yield a, (), {"comparisons": comps, "swaps": swaps}

def insertion_sort_gen(arr):
    a = arr.copy()
    n = len(a)
    comps = swaps = 0
    for i in range(1, n):
        key = a[i]
        j = i - 1
        # highlight the key position before shifting
        yield a, (i,), {"comparisons": comps, "swaps": swaps}
        while j >= 0 and a[j] > key:
            comps += 1
            a[j+1] = a[j]  # shift
            swaps += 1
            yield a, (j, j+1), {"comparisons": comps, "swaps": swaps}
            j -= 1
        if j >= 0:
            comps += 1
            yield a, (j, j+1), {"comparisons": comps, "swaps": swaps}
        a[j+1] = key
        yield a, (j+1,), {"comparisons": comps, "swaps": swaps}
    yield a, (), {"comparisons": comps, "swaps": swaps}

# ---------------------------
# Visualizer for three side-by-side subplots
# ---------------------------

class TripleSortVisualizer:
    def __init__(self, base_array, interval=80):
        self.base_array = base_array
        self.interval = interval

        # create generator instances (each gets own copy of base_array)
        self.gens = {
            "Bubble": bubble_sort_gen(self.base_array.copy()),
            "Selection": selection_sort_gen(self.base_array.copy()),
            "Insertion": insertion_sort_gen(self.base_array.copy())
        }

        self.states = {
            name: {
                "arr": self.base_array.copy(),
                "highlight": (),
                "counts": {"comparisons": 0, "swaps": 0},
                "done": False
            } for name in self.gens
        }

        # make subplots
        self.fig, axes = plt.subplots(1, 3, figsize=(16, 5))
        self.axes = {
            "Bubble": axes[0],
            "Selection": axes[1],
            "Insertion": axes[2]
        }

        # bar containers and text annotations
        self.bar_rects = {}
        self.text_comp = {}
        self.text_swaps = {}
        # setup each subplot
        max_val = max(self.base_array) if self.base_array else 1
        padding = int(max_val * 0.05)
        for name, ax in self.axes.items():
            ax.set_title(f"{name} Sort", fontsize=14)
            rects = ax.bar(range(len(self.base_array)), self.base_array, align='edge')
            ax.set_xlim(0, len(self.base_array))
            ax.set_ylim(0, max_val + padding)
            # counters
            self.text_comp[name] = ax.text(0.02, 0.95, "Comparisons: 0", transform=ax.transAxes)
            self.text_swaps[name] = ax.text(0.02, 0.88, "Swaps/Shifts: 0", transform=ax.transAxes)
            self.bar_rects[name] = rects

        # overall layout
        plt.tight_layout()

    def _color_bars(self, name):
        # reset
        for rect in self.bar_rects[name]:
            rect.set_color('C0')
        highlight = self.states[name]["highlight"]
        if isinstance(highlight, (tuple, list)):
            if len(highlight) == 2:
                i, j = highlight
                if 0 <= i < len(self.bar_rects[name]): self.bar_rects[name][i].set_color('C1')
                if 0 <= j < len(self.bar_rects[name]): self.bar_rects[name][j].set_color('C2')
            elif len(highlight) == 1:
                i = highlight[0]
                if 0 <= i < len(self.bar_rects[name]): self.bar_rects[name][i].set_color('C3')

    def _update_bars(self, name):
        for rect, val in zip(self.bar_rects[name], self.states[name]["arr"]):
            rect.set_height(val)

    def update(self, frame):
        # attempt to advance each generator once per frame (if not done)
        for name, gen in list(self.gens.items()):
            if self.states[name]["done"]:
                # already finished — keep final state displayed
                continue
            try:
                arr_state, highlight, counts = next(gen)
                self.states[name]["arr"] = arr_state.copy()
                self.states[name]["highlight"] = highlight
                self.states[name]["counts"] = counts
            except StopIteration:
                # mark done; leave last array and counts
                self.states[name]["done"] = True
                # ensure highlight cleared
                self.states[name]["highlight"] = ()
                # no more advancing for this generator

        # update visuals for all three
        for name in ("Bubble", "Selection", "Insertion"):
            self._update_bars(name)
            self._color_bars(name)
            counts = self.states[name]["counts"]
            self.text_comp[name].set_text(f"Comparisons: {counts.get('comparisons', 0)}")
            self.text_swaps[name].set_text(f"Swaps/Shifts: {counts.get('swaps', 0)}")

        # if all done, optionally stop animation (matplotlib will keep the last frame)
        if all(self.states[name]["done"] for name in self.states):
            # do nothing special — animation will simply show final sorted arrays
            pass

        # return artists (not strictly required if blit=False)
        artists = []
        for name in ("Bubble", "Selection", "Insertion"):
            artists.extend(list(self.bar_rects[name]))
            artists.append(self.text_comp[name])
            artists.append(self.text_swaps[name])
        return artists

    def run(self):
        anim = FuncAnimation(self.fig, self.update, interval=self.interval, blit=False)
        plt.show()


# ---------------------------
# Run visualizer
# ---------------------------

if __name__ == "__main__":
    visual = TripleSortVisualizer(FIXED_ARRAY, interval=75)
    visual.run()
