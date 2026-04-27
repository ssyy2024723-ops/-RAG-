# Enterprise Knowledge Graph: UI/UX Redesign Specification

## 1. Aesthetic Direction: "Industrial Neuro-Syntax"

The current "Cyber-Brutalist Elegance" relies heavily on overused cyberpunk tropes (neon chartreuse `#CCFF00`, hot pink, and heavy brutalist borders). We are pivoting to an aesthetic called **"Industrial Neuro-Syntax"**.

This direction feels like software used in a high-end biotech lab or a quantum computing facility. It is hyper-technical, utilitarian, deeply textured, but refined and understated. It avoids "gamer" neon.

**Core Principles:**
1. **Information Density over Decoration**: Borders are hair-thin (1px). Spacing is tight but meticulously aligned. 
2. **Monochromatic Depth**: Rely on extremely subtle shifts in dark grays and blacks, layered with noise/grain textures, rather than loud colors.
3. **Optic Accents**: Accent colors are muted, "technical" colors—amber (like old terminal phosphors) and sterile clinical blue, used *only* for state changes (active/focus) and data visualization.

---

## 2. Typography Stack

We are replacing the current `Space Grotesk` (too trendy/Web3) and `Syne` (too editorial) with a hyper-legible, technical stack.

*   **Primary Data / UI Text**: `JetBrains Mono` (Already in the project, we will lean into it heavily. It screams "IDE" and "Technical").
*   **Reading / Prose Text**: `Inter` is forbidden. We will use **`Geist`** (if available) or fallback to **`Helvetica Neue` / system UI** but tightly tracked. For the sake of this spec, we will assume a clean sans-serif like `SF Pro Display` / `Roboto` but styled coldly.
*   **Headers/Display**: We will use `JetBrains Mono` in uppercase, heavily tracked (letter-spacing: 0.05em), to look like terminal output or schematics.

```css
/* Typography Variables */
--font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
--font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;

--text-xs: 0.7rem;   /* uppercase, tracked out mono */
--text-sm: 0.8125rem; /* UI controls, dense */
--text-base: 0.9375rem; /* Prose/chat text */
```

---

## 3. Color Palette

Moving away from the neon `CCFF00` to an "Amber & Steel" technical palette.

```css
:root {
  /* Surfaces - The "Steel" */
  --bg-app: #0A0A0B;       /* Vantablack core */
  --bg-panel: #111113;     /* Standard panel */
  --bg-surface: #18181B;   /* Elevated surface */
  --bg-highlight: #27272A; /* Hover states */

  /* Borders - Hairline schematics */
  --border-dim: #1F1F22;
  --border-base: #27272A;
  --border-focus: #52525B;

  /* Text - High legibility */
  --text-primary: #FAFAFA;
  --text-secondary: #A1A1AA;
  --text-muted: #52525B;

  /* Accents - The "Phosphor" */
  --accent-amber: #F59E0B; /* Technical Amber - primary action */
  --accent-amber-dim: rgba(245, 158, 11, 0.15);
  
  --accent-blue: #3B82F6;  /* Clinical Blue - secondary action/links */
  --accent-blue-dim: rgba(59, 130, 246, 0.15);

  /* Semantic Data/Status */
  --status-success: #10B981;
  --status-error: #EF4444;
  --status-warning: #F59E0B;
}
```

**Texture Addition:**
The application background will feature a very subtle SVG noise overlay to give it a matte, physical hardware feel, replacing the current radial gradients and grid dots.

---

## 4. Layout Strategy: "The Cockpit"

The current `dashboard-shell.tsx` uses a standard Topbar + 3-column workspace. We will refine this into a **"Cockpit" Layout**.

*   **Global Shell**: 
    *   No more floating panels with heavy borders.
    *   The app is a single edge-to-edge frame divided by 1px solid borders (`--border-base`). No rounded corners (`border-radius: 0` globally) for major panels to emphasize the "schematic" feel.
*   **The 3-Panel Split (`workspace-section.jsx`)**:
    1.  **Left: Context Rail (Documents/Settings)**. 
        *   Width: 280px (fixed). 
        *   Dense, mono-spaced lists of documents. Looks like a file explorer in an IDE.
    2.  **Center: The Synthesizer (Chat)**. 
        *   Width: Flexible (`1fr`). 
        *   The chat interface will lose the "bubble" look. Messages will be full-width blocks separated by hairline borders. Role labels (User/AI) will be small, uppercase mono-spaced tags.
    3.  **Right: The Visualizer (Knowledge Graph)**.
        *   Width: 400px (resizable if possible, or fixed larger).
        *   Graph nodes will switch from colorful circles to technical squares or diamonds. Edges will be straight, orthogonal lines (if routing allows) or strict 1px lines without gradients.

---

## 5. UI Primitives & Components (`ui-kit.jsx`)

*   **Buttons**: Rectangular. No border-radius. 1px solid border. Hover state doesn't "lift" (no box-shadow/translate), it *illuminates* (background shifts from transparent to `--accent-amber-dim`, text to `--accent-amber`).
*   **Inputs**: Flat, `border-bottom` only (like a terminal prompt) or strict rectangles.
*   **Cards/Panels**: Removed. Information is separated by grid lines and whitespace, not "cards" floating on backgrounds.

---

## 6. Micro-interactions & Motion

*   **Philosophy**: Snappy, mechanical, instantaneous. No "bouncy" or "smooth fade" animations. 
*   **Transitions**: Almost zero. State changes should feel like a hardware switch flipping.
*   **Exception**: Data visualization (the Graph) can have fluid motion for layout calculations, but UI elements are instant.

```css
/* Replace current smooth transitions */
--transition-ui: 0ms; /* Instant mechanical feedback */
/* Use for data reveals only */
--transition-data: 150ms ease-out; 
```

## 7. Implementation Plan

1.  **Phase 1: Foundation**. Rewrite `globals.css` completely with the new variables, reset typography to JetBrains Mono/Sans, and apply the SVG noise background.
2.  **Phase 2: UI Kit**. Overhaul `ui-kit.jsx` and `dashboard.module.css`. Strip out all `border-radius`, gradients, and glow effects. Implement the "flat schematic" button and input styles.
3.  **Phase 3: Shell Layout**. Update `dashboard-shell.tsx`. Remove the floating topbar. Make it an edge-to-edge grid with 1px structural borders.
4.  **Phase 4: Workspace Refinement**. Update `workspace-section.jsx`. Convert the chat bubbles to block layouts. Adjust the Graph container to fit the new sharp aesthetic.
