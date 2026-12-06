"""Reproduce the assessment without modifying the reviewed sources."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

from pptx import Presentation

OUT = Path(__file__).resolve().parent
AGENT = OUT.parent.parent
AIMOTION = AGENT.parent.parent


def walk(shapes):
    for shape in shapes:
        yield shape
        if hasattr(shape, "shapes"):
            yield from walk(shape.shapes)


def main():
    source_files = sorted(AGENT.rglob("*"))
    manifest = []
    for path in source_files:
        if path.is_file() and OUT not in path.parents:
            manifest.append({"path": str(path.relative_to(AGENT)), "bytes": path.stat().st_size,
                             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    (OUT / "source_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    raw = []
    deck_stats = []
    for path in sorted(AGENT.glob("reference/*.pptx")) + sorted(AGENT.glob("work/*.pptx")):
        prs = Presentation(path)
        raw.append(f"# {path.name}\n")
        pages = []
        for number, slide in enumerate(prs.slides, 1):
            raw.append(f"## Slide {number}\n")
            image_count = 0
            for shape in walk(slide.shapes):
                if shape.has_text_frame and shape.text.strip():
                    raw.append(shape.text)
                if shape.has_table:
                    raw.extend(" | ".join(cell.text for cell in row.cells) for row in shape.table.rows)
                if hasattr(shape, "image"):
                    image_count += 1
                    # Original embedded images help audit information omitted by text extraction.
                    image_dir = OUT / "embedded_images" / path.stem
                    image_dir.mkdir(parents=True, exist_ok=True)
                    (image_dir / f"slide{number:02d}_image{image_count:02d}.{shape.image.ext}").write_bytes(shape.image.blob)
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text
                if notes.strip():
                    raw.append("Notes: " + notes)
            pages.append({"slide": number, "embedded_images": image_count})
        deck_stats.append({"file": path.name, "slides": len(prs.slides), "pages": pages})
    (OUT / "original_pptx_text.md").write_text("\n\n".join(raw), encoding="utf-8")

    local = AGENT / "skills/techpan"
    shared = AIMOTION / "skill/techpan"
    comparison = []
    for path in sorted(local.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            relative = path.relative_to(local)
            other = shared / relative
            comparison.append({"file": str(relative), "shared_exists": other.exists(),
                               "identical": other.exists() and path.read_bytes() == other.read_bytes()})
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    template = AGENT / "work/Tecno Card Motion_partX.pptx"
    cli = []
    for label, base in [("agent", local), ("shared", shared)]:
        command = [sys.executable, str(base / "scripts/generate_techpan.py"), "--template", str(template),
                   "--content", str(base / "references/techpan-card-content.md"), "--output", str(OUT / f"{label}_cli_output.pptx")]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
        cli.append({"copy": label, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("audited_techpan", local / "scripts/generate_techpan.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    parsing = []
    for name in ["techpan-card-content.md", "card1-fpga-platform-content.md"]:
        cards = module.parse_markdown_card_content(local / "references" / name)
        parsing.append({"file": name, "cards": [{"id": c["card_index"], "field_lengths": {
            k: len(v) for k, v in c.items() if isinstance(v, str)}} for c in cards]})
    cards = module.parse_markdown_card_content(local / "references/techpan-card-content.md")
    gen = module.TechpanGenerator(template)
    before = len(gen.prs.slides)
    slide = gen.generate_slide(**cards[0])
    out_of_bounds = [{"name": s.name, "top": s.top, "left": s.left} for s in slide.shapes
                     if s.top < 0 or s.left < 0 or s.top + s.height > gen.prs.slide_height or s.left + s.width > gen.prs.slide_width]
    api = {"slides_before": before, "slides_after_one_card": len(gen.prs.slides),
           "new_slide_pictures": sum(hasattr(s, "image") for s in slide.shapes),
           "out_of_bounds": out_of_bounds,
           "diagram_placeholder": any("Render Mermaid" in s.text for s in slide.shapes if s.has_text_frame)}
    result = {"python": sys.version, "decks": deck_stats, "copy_comparison": comparison,
              "cli_runs": cli, "parsing": parsing, "api_probe": api}
    (OUT / "verification_results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
