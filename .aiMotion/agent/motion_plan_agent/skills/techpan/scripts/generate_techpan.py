"""Generate editable four-region Techpan cards from maintained Markdown v2."""
import argparse
import json
import math
from pathlib import Path
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

GREEN = "009640"
DARK = "243A35"
SLOTS = {
    "technology description": (0.30, 0.95, 4.50, 2.40),
    "potential applications in bu/lob offer": (0.30, 3.52, 4.50, 1.72),
    "implementation diagram": (5.00, 0.95, 4.70, 2.40),
    "potential positive impacts on the offer": (5.00, 3.52, 4.70, 1.72),
}
LABELS = [
    "Technology description", "Potential applications in BU/LoB offer",
    "Implementation diagram", "Potential positive impacts on the offer",
]


def parse_markdown_card_content(md_path):
    """Parse v2 cards; retain complete diagrams and reject missing information."""
    path = Path(md_path).resolve()
    text = path.read_text(encoding="utf-8-sig")
    headers = list(re.finditer(r"^## Card (\d+): (.+)$", text, re.M))
    if not headers:
        raise ValueError("No v2 cards found. Use the maintained Card 1 file; the card index is not input.")
    cards = []
    for i, match in enumerate(headers):
        body = text[match.end(): headers[i + 1].start() if i + 1 < len(headers) else len(text)]
        sections = {}
        headings = list(re.finditer(r"^### (.+)$", body, re.M))
        for j, heading in enumerate(headings):
            key = heading[1].strip().lower()
            if key in sections:
                raise ValueError(f"Duplicate section: {key}")
            sections[key] = body[heading.end(): headings[j+1].start() if j+1 < len(headings) else len(body)].strip()
        required = list(SLOTS) + ["status", "evidence and notes"]
        missing = [k for k in required if not sections.get(k)]
        if missing:
            raise ValueError(f"Card {match[1]} missing v2 sections: {missing}. Migrate legacy format explicitly.")
        number = int(match[1])
        if number < 1 or number in [c["card_index"] for c in cards]:
            raise ValueError(f"Invalid or duplicate card ID: {number}")
        card = dict(card_index=number, title=match[2].strip(), sections=sections, base=path.parent)
        card["diagram"] = parse_diagram(sections["implementation diagram"], path.parent)
        cards.append(card)
    return cards


def parse_diagram(text, base):
    fence = re.search(r"^"+chr(96)*3+r"techpan-diagram\s*\n(.*?)\n"+chr(96)*3+r"\s*$", text, re.S | re.M)
    if fence:
        data = json.loads(fence[1])
        nodes = data.get("nodes", [])
        if not nodes:
            raise ValueError("Diagram needs nodes.")
        ids = set()
        for node in nodes:
            if not isinstance(node.get("id"), str) or node["id"] in ids or not node.get("text"):
                raise ValueError("Diagram nodes need unique string IDs and text.")
            ids.add(node["id"])
            box = node.get("box", [])
            if len(box) != 4 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in box):
                raise ValueError("Invalid diagram box.")
            x,y,w,h = box
            if min(x,y) < 0 or min(w,h) <= 0 or x+w > 1.000001 or y+h > 1.000001:
                raise ValueError("Diagram box outside inner region.")
            if node.get("kind", "normal") not in ("normal","primary","external","note"):
                raise ValueError("Unknown diagram node kind.")
        for edge in data.get("edges", []):
            if edge.get("from") not in ids or edge.get("to") not in ids:
                raise ValueError("Unknown diagram edge endpoint.")
            for key, default in (("from_port","right"),("to_port","left")):
                if edge.get(key,default) not in ("left","right","top","bottom"):
                    raise ValueError("Invalid diagram edge port.")
            for key in ("from_offset", "to_offset"):
                value = edge.get(key, .5)
                if not isinstance(value, (float, int)) or not math.isfinite(value) or not 0 <= value <= 1:
                    raise ValueError("Invalid diagram port offset.")
            if edge.get("kind", "control") not in ("control", "power", "sync"):
                raise ValueError("Invalid diagram edge kind.")
            if not isinstance(edge.get("bidirectional", False), bool):
                raise ValueError("bidirectional must be a boolean.")
            for point in edge.get("via", []):
                if len(point) != 2 or not all(isinstance(v,(float,int)) and math.isfinite(v) and 0 <= v <= 1 for v in point):
                    raise ValueError("Invalid diagram route.")
        return {"native": data}
    picture = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", text.strip())
    if picture:
        path = (base / picture[2]).resolve()
        if not path.is_file():
            raise ValueError(f"Missing local diagram: {path}")
        return {"image": path, "caption": picture[1]}
    raise ValueError("Diagram must be complete techpan-diagram JSON or one local Markdown image.")


class TechpanGenerator:
    def __init__(self, template_path, output_path=None):
        self.template_path = Path(template_path).resolve()
        source = Presentation(str(self.template_path))
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = source.slide_width, source.slide_height
        if abs(self.prs.slide_width / 914400 - 10) > .01 or abs(self.prs.slide_height / 914400 - 5.625) > .01:
            raise ValueError("This layout requires the Tecno Card 10 x 5.625 inch template.")
        self.output_path = Path(output_path).resolve() if output_path else None
        self.prs.core_properties.title = "Technology Panorama — Motion"
        self.prs.core_properties.subject = "Proposed implementation; validation pending"

    def box(self, slide, bounds, fill=None, line=None, name=None):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *(Inches(v) for v in bounds))
        shape.name = name or "panel"
        shape._element.spPr.append(OxmlElement("a:effectLst"))
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor.from_string(fill)
        else:
            shape.fill.background()
        if line:
            shape.line.color.rgb = RGBColor.from_string(line)
            shape.line.width = Pt(.7)
        else:
            shape.line.fill.background()
        return shape

    def text(self, slide, bounds, lines, size=11.2, color=DARK, bold=False, center=False, name="text"):
        shape = slide.shapes.add_textbox(*(Inches(v) for v in bounds))
        shape.name = name
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(.035)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE if center else MSO_ANCHOR.TOP
        if isinstance(lines, str):
            lines = lines.split("\n")
        for i, raw in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            is_heading = raw.startswith("**") and raw.endswith("**")
            bullet = raw.startswith("- ")
            clean = raw[2:] if bullet else raw
            clean = clean.replace("**", "")
            p.text = clean
            p.font.name = "Arial"
            p.font.size = Pt(size)
            p.font.bold = bold or is_heading
            p.font.color.rgb = RGBColor.from_string(color)
            p.space_after = Pt(4 if bullet else 1.5)
            p.line_spacing = 1.06
            p.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
            ppr = p._p.get_or_add_pPr()
            if bullet:
                ppr.set("marL", "100000")
                ppr.set("indent", "-90000")
                b = OxmlElement("a:buChar")
                b.set("char", "\u2022")
                ppr.append(b)
            for run in p.runs:
                east = OxmlElement("a:ea")
                east.set("typeface", "Microsoft YaHei")
                run._r.get_or_add_rPr().append(east)
        return shape

    @staticmethod
    def port(box, port, offset=.5):
        x,y,w,h = box
        return {"left":(x,y+h*offset), "right":(x+w,y+h*offset),
                "top":(x+w*offset,y), "bottom":(x+w*offset,y+h)}[port]

    def diagram(self, slide, spec, bounds):
        x,y,w,h = bounds
        inner = (x+.15,y+.43,w-.30,h-.73)
        ix,iy,iw,ih = inner
        if "image" in spec:
            from PIL import Image
            with Image.open(spec["image"]) as image:
                pw,ph = image.size
            scale = min(iw/pw, ih/ph)
            self.prs.slides[-1].shapes.add_picture(str(spec["image"]),
                Inches(ix+(iw-pw*scale)/2), Inches(iy+(ih-ph*scale)/2),
                width=Inches(pw*scale), height=Inches(ph*scale))
            caption = spec.get("caption","")
        else:
            data = spec["native"]
            nodes = {n["id"]: n for n in data["nodes"]}
            def actual(point): return (ix+point[0]*iw, iy+point[1]*ih)
            for edge in data.get("edges",[]):
                a = self.port(nodes[edge["from"]]["box"], edge.get("from_port","right"), edge.get("from_offset",.5))
                b = self.port(nodes[edge["to"]]["box"], edge.get("to_port","left"), edge.get("to_offset",.5))
                points = [a] + edge.get("via",[]) + [b]
                for j,(start,end) in enumerate(zip(points,points[1:])):
                    ax,ay = actual(start); bx,by = actual(end)
                    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(ax),Inches(ay),Inches(bx),Inches(by))
                    conn.name = f"edge:{edge['from']}:{edge['to']}:{j}"
                    kind = edge.get("kind", "control")
                    conn.line.color.rgb = RGBColor.from_string({"control":"637B73", "power":"B66A12", "sync":"0078D4"}[kind])
                    conn.line.width = Pt(1.6 if kind == "power" else 1.1)
                    conn._element.spPr.append(OxmlElement("a:effectLst"))
                    if kind == "sync":
                        dash = OxmlElement("a:prstDash")
                        dash.set("val", "dash")
                        conn.line._get_or_add_ln().append(dash)
                    if j == 0 and edge.get("bidirectional", False):
                        arrow = OxmlElement("a:headEnd")
                        arrow.set("type", "triangle")
                        arrow.set("len", "sm")
                        arrow.set("w", "sm")
                        conn.line._get_or_add_ln().append(arrow)
                    if j == len(points)-2:
                        arrow = OxmlElement("a:tailEnd")
                        arrow.set("type","triangle")
                        if edge.get("bidirectional", False):
                            arrow.set("len", "sm")
                            arrow.set("w", "sm")
                        conn.line._get_or_add_ln().append(arrow)
            for node in data["nodes"]:
                nx,ny,nw,nh = node["box"]
                b = (ix+nx*iw,iy+ny*ih,nw*iw,nh*ih)
                kind = node.get("kind","normal")
                fill = {"normal":"EFF6F2","primary":GREEN,"external":"EEF1F4","note":"FFFFFF"}[kind]
                self.box(slide,b,fill,GREEN if kind != "external" else "86969D","node:"+node["id"])
                self.text(slide,(b[0]+.01,b[1]+.01,b[2]-.02,b[3]-.02),node["text"],
                          size=9.2,color="FFFFFF" if kind=="primary" else DARK,center=True,name="node-label:"+node["id"])
            caption = data.get("caption","")
        if caption:
            self.text(slide,(x+.15,y+h-.25,w-.30,.19),caption,size=8.3,color="576C64",name="diagram-caption")

    def generate_slide(self, card):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor(255,255,255)
        self.text(slide,(.30,.14,9.4,.39),f"Card {card['card_index']}: {card['title']}",size=23,bold=True,color=GREEN,name="card-title")
        self.text(slide,(.32,.61,9.3,.22),card["sections"]["status"],size=10,color="65756E",name="card-status")
        for label in LABELS:
            key=label.lower()
            x,y,w,h = SLOTS[key]
            self.box(slide,(x,y,w,h),"FFFFFF",GREEN,"region:"+key)
            self.box(slide,(x,y,w,.32),GREEN,None,"header-bg:"+key)
            self.text(slide,(x+.10,y+.045,w-.20,.25),label,size=11.6,bold=True,color="FFFFFF",name="header:"+key)
            if key=="implementation diagram":
                self.diagram(slide,card["diagram"],(x,y,w,h))
            else:
                lines=[s.strip() for s in card["sections"][key].splitlines() if s.strip()]
                self.text(slide,(x+.12,y+.43,w-.24,h-.51),lines,
                          size=11.2 if key=="technology description" else 10.7,name="body:"+key)
        self.text(slide,(.32,5.37,9.2,.16),"Internal | Proposed design / targets, not measured results | Sources and verification gates in slide notes",
                  size=8,color="69756E",name="footer")
        slide.notes_slide.notes_text_frame.text = (
            f"Card {card['card_index']} | {card['title']}\n{card['sections']['status']}\n\n"
            +card["sections"]["evidence and notes"]+"\n\nDiagram source:\n"+card["sections"]["implementation diagram"])
        return slide

    def validate(self):
        problems=[]
        for i,slide in enumerate(self.prs.slides,1):
            for shape in slide.shapes:
                if min(shape.left,shape.top)<0 or shape.left+shape.width>self.prs.slide_width+2 or shape.top+shape.height>self.prs.slide_height+2:
                    problems.append(f"Slide {i}: out of bounds: {shape.name}")
        if problems:
            raise ValueError("\n".join(problems))
        return {"slides":len(self.prs.slides),"geometry":"pass","visual_review":"required after rendering"}

    def save(self, output_path=None):
        output=Path(output_path or self.output_path).resolve()
        if output==self.template_path:
            raise ValueError("Output must not overwrite the template.")
        result=self.validate()
        output.parent.mkdir(parents=True,exist_ok=True)
        self.prs.save(str(output))
        result["output"]=str(output)
        output.with_suffix(".validation.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template",required=True)
    parser.add_argument("--content",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--card",type=int)
    args=parser.parse_args()
    try:
        if Path(args.output).resolve() in (Path(args.template).resolve(),Path(args.content).resolve()):
            raise ValueError("Output must differ from both input files.")
        cards=parse_markdown_card_content(args.content)
        if args.card is not None:
            cards=[c for c in cards if c["card_index"]==args.card]
        if not cards:
            raise ValueError(f"No card matching {args.card}.")
        gen=TechpanGenerator(args.template,args.output)
        for card in cards:
            gen.generate_slide(card)
        print(json.dumps(gen.save(),ensure_ascii=True))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2,f"Techpan: {exc}\n")


if __name__=="__main__":
    main()
