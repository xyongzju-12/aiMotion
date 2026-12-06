# Tecno Card Motion — four-region layout and content format

## Source layout

Source: `work/Tecno Card Motion_partX.pptx`, 5 slides, 10 × 5.625 inches. Mapping checked against rendered original slide 1 on 2026-09-20. Earlier instructions incorrectly placed both applications and impacts at lower left.

| Source slot | Slide 1 x / y / w / h (inches) | Meaning |
|---|---|---|
| TextBox 21 | 0.210 / 0.302 / 4.999 / 0.505 | Card title |
| Upper Rectangle 18 | 0.475 / 1.272 / 4.475 / 1.939 | Technology description |
| Lower Rectangle 18 | 0.475 / 3.724 / 4.468 / 1.708 | Potential applications in BU/LoB offer |
| Right Rectangle 9 | 5.326 / 3.159 / 4.318 / 2.171 | Potential positive impacts on the offer |
| Right pictures and overlays | Main picture: 5.694 / 0.238 / 3.200 / 2.638 | Implementation diagram |

Slide 2 has different lower-box positions. Extract by shape role and geometry, not a fixed y-coordinate for every slide. Read nested group headers. Preserve empty Card 3–5 regions; their titles are not benefit content.

## Maintained generation layout

A full-width title band and four regions below retain the requested semantic positions and aspect ratio while making room for the FPGA diagram.

| Region | x / y / w / h (inches) |
|---|---|
| Technology description | 0.30 / 0.95 / 4.50 / 2.40 |
| Applications | 0.30 / 3.52 / 4.50 / 1.72 |
| Implementation diagram | 5.00 / 0.95 / 4.70 / 2.40 |
| Positive impacts | 5.00 / 3.52 / 4.70 / 1.72 |

Green header bands, white content, thin green borders; Arial and Microsoft YaHei for CJK. Prefer 11–12 pt body at this size. No silent truncation or font shrinking.

## Markdown input v2

Each card starts with `## Card N: Title`. Positive integer IDs must be unique. Required headings are case-insensitive. List items become separate paragraphs; `**Subheading**` becomes bold.

```text
## Card 1: Servo Drive NG Platform — FPGA
### Technology description
- Mechanism and scoped target.
### Potential applications in BU/LoB offer
- Product — application and capability.
### Implementation diagram
<techpan-diagram JSON fence, or Markdown image with local path>
### Potential positive impacts on the offer
**For customer benefits**
- Expected customer value.
**For Schneider Electric benefits**
- Expected platform value.
### Status
Proposed implementation / validation pending.
### Evidence and notes
Sources, target/assumption distinctions and technical-plan link.
```

### Native editable diagram

A fenced `techpan-diagram` JSON object contains:

- `nodes`: unique `id`, `text`, `box: [x,y,w,h]` normalized to the diagram inner rectangle (0–1), optional `kind` (`normal`, `primary`, `external`, `note`).
- `edges`: `from`, `to`, optional `from_port` / `to_port` (`left`, `right`, `top`, `bottom`), optional normalized `via: [[x,y],...]`; arrows terminate at the target.
- For branched buses, optional `from_offset` / `to_offset` (0–1, default 0.5) selects an attachment point along the chosen side. Optional `kind` distinguishes `control` (green-gray), `sync` (blue dashed) and `power` (orange, thicker). `bidirectional: true` adds a return arrow for actual two-way energy exchange; it must not imply an ordinary rectifier can regenerate to the grid.
- `caption`: optional plain text below the diagram in a reserved area.

Node text supports JSON newline escapes. Use about 6–9 blocks. Label external plant and protection boundaries. Coordinates and references are validated; Mermaid source is not inserted as presentation text.

Alternatively use `![Description](relative/local-image.png)`, resolved relative to the content file and fitted without distortion.

### Failure behavior

Missing sections, duplicate IDs, invalid diagrams, legacy format, unmatched card selection and output equal to an input fail clearly. There is no fixed 1–5 card limit. Evidence accompanies the card in speaker notes. Geometry checks supplement actual PowerPoint/LibreOffice rendering.
