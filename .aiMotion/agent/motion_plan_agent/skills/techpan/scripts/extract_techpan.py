"""Extract the five-card Tecno Motion template without inventing empty content."""
import argparse
import hashlib
import json
from pathlib import Path
from pptx import Presentation


def shape_text(shape):
    if shape.has_text_frame:
        return shape.text.replace('\v', '\n').strip()
    if shape.has_table:
        return '\n'.join(' | '.join(c.text for c in r.cells) for r in shape.table.rows)
    if hasattr(shape, 'shapes'):
        return '\n'.join(filter(None, (shape_text(s) for s in shape.shapes)))
    return ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    source, output = Path(args.template).resolve(), Path(args.output).resolve()
    if source == output:
        parser.error('Output must differ from template.')
    prs = Presentation(source)
    pages = []
    md = ['# Tecno Card Motion (Part X) — 按原始四区域提取',
          f'> 源文件：`{source.name}`；页数：{len(prs.slides)}；提取器：extract_techpan.py。',
          '> 映射：左上 Technology description；左下 Potential applications in BU/LoB offer；右上实现图；右下 Potential positive impacts on the offer。',
          '> 本文件保留源文本；空白表示源未填写。客户与 SE 收益属于右下区域。原图须结合 PPT 视觉读取；不从主题推造算法或收益。']
    for index, slide in enumerate(prs.slides, 1):
        shapes = list(slide.shapes)
        left = sorted([s for s in shapes if s.name == 'Rectangle 18'], key=lambda s: s.top)
        right = [s for s in shapes if s.name == 'Rectangle 9']
        title = [s for s in shapes if s.name == 'TextBox 21']
        if len(left) != 2 or len(right) != 1 or len(title) != 1:
            parser.error(f'Slide {index}: unrecognized template roles; inspect geometry instead of guessing.')
        if not (left[0].left < prs.slide_width/2 and left[1].left < prs.slide_width/2 and right[0].left > prs.slide_width/2):
            parser.error(f'Slide {index}: template region geometry changed.')
        diagram_shapes = [s for s in shapes if s.left > prs.slide_width/2 and s.top < right[0].top-250000]
        page = {'slide': index, 'title': shape_text(title[0]), 'regions': {}, 'shapes': []}
        md.append(f'## Slide {index}: {page["title"]}')
        for name, shape in [('Technology description', left[0]),
                            ('Potential applications in BU/LoB offer', left[1]),
                            ('Potential positive impacts on the offer', right[0])]:
            text = shape_text(shape)
            page['regions'][name] = {'shape_id': shape.shape_id, 'text': text,
                'bounds_inches': [round(v/914400,6) for v in (shape.left,shape.top,shape.width,shape.height)]}
            md.extend([f'### {name}', text or '（原始区域为空，未补写内容。）'])
        md.append('### Implementation diagram')
        md.append('右上原始图形对象：'+', '.join(f'{s.name} (id={s.shape_id})' for s in diagram_shapes)
                  if diagram_shapes else '（原始右上区域未提供实现图。）')
        page['diagram_shape_ids'] = [s.shape_id for s in diagram_shapes]
        for s in shapes:
            page['shapes'].append({'id':s.shape_id,'name':s.name,'type':int(s.shape_type),
                'bounds_inches':[round(v/914400,6) for v in (s.left,s.top,s.width,s.height)],'text':shape_text(s)})
        if slide.has_notes_slide:
            page['notes'] = slide.notes_slide.notes_text_frame.text
            if page['notes'].strip():
                md.extend(['### Source notes',page['notes']])
        pages.append(page)
    manifest = {'source': source.name, 'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                'slide_size_inches':[prs.slide_width/914400,prs.slide_height/914400], 'slides':pages}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text('\n\n'.join(md)+'\n',encoding='utf-8')
    output.with_suffix('.layout.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Extracted {len(pages)} slides to {output}')


if __name__ == '__main__':
    main()
