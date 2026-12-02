# Flex Mouse Grid — Saved Points System: Learnings for Mouse-Clock

Researched from `flex-mouse-grid` source to identify ideas worth bringing into mouse-clock.

---

## How Flex Mouse Grid's Points System Works

**Storage (`FlexStore`):**
- Custom wrapper around Talon's `storage.get/set` API
- Keyed by `actions.app.name()` — per-application namespacing
- Points stored relative to window rect (not absolute screen coords) — survives window moves
- Each label can hold a *list* of points for ordinal selection

**Core operations:**
- `map <word>` — save current mouse position as a named point
- `unmap <word>` — delete a named point
- `unmap everything` — clear all points for current app
- `points` — toggle visibility overlay
- `point <word>` — jump to saved location
- `point <word> <number>` — jump to Nth point in list
- `point <word> next/last` — cycle through list (tracks last-visited index)
- `point click <word>` — click a saved point

**Rendering:**
- Points drawn as labels on canvas with transparent background box + white dot
- If multiple points under same label: shows "label (1)", "label (2)"
- Persistent across commands; toggleable

---

## Ideas for Mouse-Clock

### 1. Named Location Storage (highest value)
Add a `saved_points` system using the same FlexStore pattern:
```python
class FlexStore:
    def __init__(self, id, default_getter):
        self.id = f"mouse-clock.{id}"
        self.storage = storage.get(self.id, default_getter())

    def save(self, app_data):
        self.storage[actions.app.name()] = app_data.copy()
        storage.set(self.id, self.storage)

    def load(self):
        return self.storage.get(actions.app.name(), self.default_getter())
```
Voice commands: `save clock point <name>`, `clock point <name>`, `delete clock point <name>`

### 2. Window-Relative Coordinates
Store points as offsets from `ui.active_window().rect` origin — points stay valid when windows move/resize.

### 3. Ordinal Lists + Cycling
Allow multiple positions under one label. Track `last_visited_index` per label, enable `clock point <name> next/last` cycling.

### 4. Visual Markers on Clock
Render saved points as persistent dots/labels on the clock overlay. Toggle with `show points` / `hide points`.

### 5. App-Scoped Workflow Examples
- VS Code: `point debug console` → debug panel
- Slack: `point search box` → search bar
- Browser: `point address bar` → URL bar

---

## Implementation Phases

1. **Core storage** — FlexStore, save/load/delete point methods in MouseClockCore
2. **Voice commands** — `save clock point`, `clock point`, `delete clock point`
3. **List support** — ordinal indexing, next/last cycling
4. **Rendering** — draw saved points on clock face
5. **App scoping** — auto load/save on app switch

---

## Key Code Pattern to Borrow

```python
# Window-relative point saving
rect = ui.active_window().rect
rel_x = mouse_x - rect.x
rel_y = mouse_y - rect.y

# Restoring
rect = ui.active_window().rect
actions.mouse_move(rect.x + rel_x, rect.y + rel_y)
```
