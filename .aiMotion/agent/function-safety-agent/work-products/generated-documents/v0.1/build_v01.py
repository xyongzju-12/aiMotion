import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

import fitz
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
WORKSPACE = next(parent for parent in ROOT.parents if (parent / '.aiMotion').is_dir())
PACKAGE = WORKSPACE / '.aiMotion/agent/function-safety-agent'
TEMPLATES = PACKAGE / 'work-products/concept_template'
sys.path.insert(0, str(PACKAGE / 'skills/safety-sch-analyzer/scripts'))
from export_markdown_documents import parse_markdown

SC = ROOT / 'LXM18H_STO_SC_FW_v0.1.md'
SRS = ROOT / 'LXM18H_STO_SRS_FW_v0.1.md'
DEVICE = WORKSPACE / '.aiMotion/reference_base/MCU/STM32C031.pdf'
HEADINGS = [
    ('1', 'Introduction'), ('2', 'Safety-Related Requirements'), ('2.1', 'Standards'),
    ('2.2', 'Description of Safety Function'), ('3', 'Technical Data'),
    ('3.1', 'Functional Safety / Platform'), ('3.2', 'Inputs / Outputs'),
    ('3.3', 'Power Supply Monitoring'), ('3.4', 'Clock and Watchdog Monitoring'),
    ('4', 'Operational Readiness'), ('4.1', 'Power-On Self-Test (POST)'),
    ('4.2', 'Faults During RUN Mode'), ('4.3', 'Faults During FAULT Mode'),
    ('5', 'Freedom From Interference (FFI) Requirements'), ('6', 'Non-Functional Requirements'),
    ('7', 'Requirements for Installation & Maintenance'),
]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def concept_id(number):
    return 'STO-SC_FW-' + number


def verify_device(data):
    with fitz.open(DEVICE) as document:
        pages = [page.get_text() for page in document]
    checks = {
        'Cortex-M0+': 'Cortex' in pages[0] and 'M0+' in pages[0],
        '48MHzMaximum': '48 MHz' in pages[0],
        'FlashK4_16KB': '4 = 16 Kbytes' in pages[103],
        'SRAM12KBParity': '12 Kbytes' in pages[0] and 'parity' in pages[0].lower(),
        'MPUPresent': 'Memory protection unit' in pages[10],
        'ADC_IN17_18_19': all(channel in pages[31] for channel in ['ADC_IN17', 'ADC_IN18', 'ADC_IN19']),
        'PA11PA12DefaultRemap': 'default mapping' in pages[34] and 'SYSCFG_CFGR1' in pages[34],
        'IWDGIndependentLSI': 'LSI' in pages[21] and 'Independent of the main clock' in pages[21],
        'U6Temperature': '6 = -40 to 85' in pages[103],
    }
    assert all(checks.values()), checks
    save_json(ROOT / 'device_verification.json', {
        'device': 'STM32C031K4U6', 'document': DEVICE.relative_to(WORKSPACE).as_posix(),
        'document_sha256': digest(DEVICE), 'revision': 'DS13867 Rev 1', 'checks': checks,
        'facts': data['device_sources'], 'restricted_source_redistributed': False,
        'limitations': 'Source-level capability verification only; fitted silicon, register configuration and target behavior unverified.',
    })


def build_trace(data):
    concepts = {concept_id(f'{index:03d}'): [] for index in range(1, 25)}
    rows = []
    for requirement in data['requirements']:
        parents = [concept_id(number) for number in requirement['concepts']]
        case = 'VV-' + requirement['id'].removeprefix('STO-SRS_FW-')
        row = dict(requirement, concept_ids=parents, verification_case=case,
                   implementation_status='Not implemented in this task', verification_status='Not executed')
        rows.append(row)
        for parent in parents:
            concepts[parent].append(requirement['id'])
    assert all(concepts.values())
    trace = {'version': data['version'], 'SC_to_SRS': concepts,
             'SRS_to_SC': {row['id']: row['concept_ids'] for row in rows}, 'requirements': rows,
             'hardware_gaps': data['open_hardware_gaps'], 'parameters': data['parameters'],
             'limitation': 'Bidirectional document links are not executed validation evidence.'}
    save_json(ROOT / 'traceability.json', trace)
    lines = ['# v0.1 Bidirectional Traceability', '', 'Status: draft trace links; implementation, testing and independent assessment pending.',
             '', '## SC to SRS', '', '| Concept ID | Derived requirements |', '|---|---|']
    for parent, children in concepts.items():
        lines.append('| ' + parent + ' | ' + ', '.join(children) + ' |')
    lines += ['', '## SRS to SC, Sources and Verification', '',
              '| Requirement | Concept elements | Sources | Verification case / method | Acceptance blockers |', '|---|---|---|---|---|']
    for row in rows:
        lines.append('| ' + ' | '.join([row['id'], ', '.join(row['concept_ids']), ', '.join(row['sources']),
                                      row['verification_case'] + ': ' + row['verification'], ', '.join(row['blockers']) or 'None for document inspection']) + ' |')
    lines += ['', '## Open Parameters', '', '| Parameter | Value | Owner | Meaning |', '|---|---|---|---|']
    for name, value in data['parameters'].items():
        lines.append('| ' + name + ' | OPEN - not an acceptance default | ' + value['owner'] + ' | ' + value['meaning'] + ' |')
    lines += ['', 'All HW-G01 through HW-G13 remain open. Missing approved parameters or closure evidence block the affected acceptance and safety baseline.',
              '', '## Source Registry', '']
    for group in ['owner_sources', 'device_sources', 'standard_sources']:
        for name, source in data[group].items():
            label = source if isinstance(source, str) else source['fact'] + ' Datasheet pages: ' + ', '.join(map(str, source['pages'])) + '.'
            lines.append('- ' + name + ': ' + label)
    lines += ['', 'SCH source IDs refer to the current hardware report and its pin-level evidence. Source hashes are retained in source_manifest.json.', '']
    (ROOT / 'traceability.md').write_text('\n'.join(lines), encoding='utf-8')
    return rows, concepts


def build_srs(data, rows):
    lines = ['# LXM18H STO Firmware Safety Requirements Specification', '',
             'Version: v0.1 | Date: 2026-10-08 | Status: PROVISIONAL DESIGN DRAFT', '',
             'Author role: safety-expert. Independent review and human approval: pending. Requirements are proposed; implementation and validation have not been executed.', '']
    for number, title in HEADINGS:
        lines += ['#' * (2 + number.count('.')) + ' ' + number + '. ' + title, '']
        if number == '1':
            lines += ['This new SRS is derived from [the architecture-first Safety Concept](LXM18H_STO_SC_FW_v0.1.md) and current hardware evidence, not historical generated claims. SC means Safety Concept; software systematic capability SC 2 is a different term.', '',
                      'SIL 3 / PL e are system targets. IEC 61508-3 SC 2 is the owner-provided external-assessor-confirmed software allocation; its actual decision record and applicability evidence remain required. No achieved integrity or certification is claimed.', '',
                      'Template conventions retained: seven main sections, stable STO-SRS_FW-S/DIAG/FFI/NS identifiers and Req. No./Name/History requirement records. Sources, concept links, rationale, acceptance, verification and blockers extend each record for reviewability.', '']
        if number == '2.1':
            lines += ['Applicability: IEC 61508-3 software lifecycle/SC 2; IEC 61508-2 hardware integrity/DC/SFF; IEC 61800-5-2 STO; EN ISO 13849-1 PL e software/validation. Guidance is topic-level; applicable normative editions, EN adoption and exact clause mapping remain open.', '']
        if number == '2.2':
            lines += ['Safe state means preventing torque-producing drive actuation. High impedance is not itself proof of gate inhibition or instant zero mechanical torque. STO does not provide isolation, controlled stopping or load holding.', '']
        if number == '3.1':
            lines += ['Device capability verified from local DS13867 Rev 1: Cortex-M0+, up to 48 MHz, K4=16 KB Flash, 12 KB SRAM with parity, MPU and CRC; UFQFPN32/U6 operating-temperature suffix. Fitted BOM and actual firmware configuration remain unverified.', '']
        if number == '3.2':
            lines += ['Physical pin baseline: IC24.19/21 STO tests, .22/23 feedback, .10/14 buffer tests, .7/12 buffer feedback, .15/16/17 analog supplies (ADC_IN17/18/19), .28/29 digital supply inputs and .30/31 inhibit commands. PA11/PA12 default remap must be controlled.', '']
        if number == '4.2':
            lines += ['Active diagnostic injection is provisionally restricted to approved inhibited states until TEST_ENVELOPE and credited interval feasibility are validated. This restriction does not by itself establish online diagnostic coverage.', '']
        for row in rows:
            if row['section'] != number:
                continue
            lines += ['###' + ('#' if number.count('.') else '') + ' ' + row['id'] + ' - ' + row['name'], '',
                      '| Field | Value |', '|---|---|']
            fields = [('Req. No.', row['id']), ('Name', row['name']), ('History', '2026-10-08: v0.1 fresh derivation'),
                      ('Requirement', row['statement']), ('Rationale', row['rationale']), ('Source IDs', ', '.join(row['sources'])),
                      ('SC Link', ', '.join(row['concept_ids'])), ('Acceptance Criteria', row['acceptance']),
                      ('Verification', row['verification']), ('Verification Case', row['verification_case']),
                      ('Acceptance Blockers', ', '.join(row['blockers']) or 'None for document inspection'),
                      ('Evidence Status', 'Proposed requirement; implementation and verification pending')]
            lines += ['| ' + field + ' | ' + value + ' |' for field, value in fields]
            lines.append('')
    lines += ['## 8. Traceability and Baseline Gate', '',
              'See [traceability.md](traceability.md), [traceability.json](traceability.json) and [requirements.json](requirements.json) for both trace directions, sources, acceptance criteria and verification cases. No orphan concept or requirement is permitted.', '',
              'All thirteen HW-G items remain open. All parameters below are OPEN; an unapproved value cannot produce acceptance PASS. These are draft acceptance blockers, not permission to operate.', '',
              '| Parameter | Unit / scope | Approval owner |', '|---|---|---|']
    lines += ['| ' + name + ' | ' + value['unit'] + ' | ' + value['owner'] + ' |' for name, value in data['parameters'].items()]
    lines += ['', 'Gate: CONDITIONAL for independent review of the draft; BLOCKED for safety-credit baseline, implementation release and certification claims.', '']
    SRS.write_text('\n'.join(lines), encoding='utf-8')


def draw_architecture():
    image = Image.new('RGB', (2200, 950), '#F4F7F5')
    canvas = ImageDraw.Draw(image)
    font_path = 'C:/Windows/Fonts/segoeui.ttf'
    font = ImageFont.truetype(font_path, 32)
    title_font = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 44)
    canvas.text((55, 28), 'Safety Concept v0.1 | Hardware paths + proposed MCU supervision', font=title_font, fill='#182C25')
    boxes = {
        'A': (55, 160, 345, 275, 'CN5 Channel A\nPC1 / STO1_EN', '#20709A'),
        'B': (405, 160, 695, 275, 'CN5 Channel B\nPC3 / STO2_EN', '#177A72'),
        'PWM': (55, 375, 345, 490, 'RZ PWM x6\nNo software credit', '#52675D'),
        'BA': (405, 375, 695, 490, 'IC10 buffer\nOE1 + OE2', '#20709A'),
        'BB': (755, 375, 1045, 490, 'IC11 buffer\nOE1 + OE2', '#177A72'),
        'H': (1105, 375, 1395, 490, 'CN8 / S2\nMating unverified', '#A45A16'),
        'D': (1455, 375, 1745, 490, 'Power drivers\nFitted variant open', '#52675D'),
        'I': (1805, 375, 2135, 490, 'IGBT motor gates\nOutcome to validate', '#52675D'),
        'M': (405, 660, 815, 790, 'IC24 STM32C031K4U6\nTest / observe / inhibit', '#009530'),
        'F': (55, 660, 345, 790, 'IC13 feedback\nShared package', '#A34457'),
        'OR': (965, 660, 1395, 790, 'IC17 / IC19 -> OE2\nAuthority / variant open', '#009530'),
    }
    for left, top, right, bottom, label, color in boxes.values():
        canvas.rectangle((left, top, right, bottom), fill='white', outline=color, width=4)
        canvas.rectangle((left, top, right, top+7), fill=color)
        for offset, line in enumerate(label.split('\n')):
            bounds = canvas.textbbox((0, 0), line, font=font)
            assert bounds[2] - bounds[0] < right - left - 16, line
            canvas.text((left+12, top+25+offset*40), line, font=font, fill='#182C25')
    def arrow(points, color='#009530'):
        canvas.line(points, fill=color, width=5)
        end = points[-1]
        before = points[-2]
        if end[0] > before[0]:
            triangle = [(end[0], end[1]), (end[0]-14, end[1]-9), (end[0]-14, end[1]+9)]
        elif end[0] < before[0]:
            triangle = [(end[0], end[1]), (end[0]+14, end[1]-9), (end[0]+14, end[1]+9)]
        elif end[1] > before[1]:
            triangle = [(end[0], end[1]), (end[0]-9, end[1]-14), (end[0]+9, end[1]-14)]
        else:
            triangle = [(end[0], end[1]), (end[0]-9, end[1]+14), (end[0]+9, end[1]+14)]
        canvas.polygon(triangle, fill=color)
    for first, second in [('PWM','BA'), ('BA','BB'), ('BB','H'), ('H','D'), ('D','I'), ('F','M'), ('M','OR')]:
        source, target = boxes[first], boxes[second]
        arrow([(source[2]+3, (source[1]+source[3])//2), (target[0]-3, (target[1]+target[3])//2)])
    arrow([(200, 278), (200, 325), (550, 325), (550, 372)], '#20709A')
    arrow([(550, 278), (550, 300), (900, 300), (900, 372)], '#177A72')
    arrow([(1050, 657), (1050, 580), (640, 580), (640, 493)])
    arrow([(1220, 657), (1220, 555), (940, 555), (940, 493)])
    canvas.text((55, 860), 'Derived concept illustration, not a validation result. Diagnostic credit, timing and shared-resource robustness remain open.', font=font, fill='#52675D')
    image.save(ROOT / 'architecture.png')


def draw_states():
    image = Image.new('RGB', (2200, 930), '#F4F7F5')
    canvas = ImageDraw.Draw(image)
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 34)
    title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 48)
    canvas.text((65, 35), 'Proposed safety state authority | v0.1', font=title, fill='#182C25')
    states = [('INIT_INHIBIT', (65, 190, 650, 300)), ('POST_INHIBIT', (810, 190, 1395, 300)),
              ('READY', (1555, 190, 2140, 300)), ('FAULT_LATCHED', (65, 610, 950, 730)),
              ('STO_ACTIVE', (1435, 610, 2140, 730))]
    for name, box in states:
        canvas.rectangle(box, fill='white', outline='#009530' if name == 'READY' else '#A45A16', width=4)
        canvas.text((box[0]+25, box[1]+35), name, font=font, fill='#182C25')
    for start, end in [((650,245),(810,245)), ((1395,245),(1555,245)), ((1845,300),(1845,610))]:
        canvas.line([start,end], fill='#009530', width=5)
        canvas.ellipse((end[0]-7,end[1]-7,end[0]+7,end[1]+7), fill='#009530')
    canvas.text((1555, 410), 'STO demand', font=font, fill='#52675D')
    canvas.line([(1435,670),(950,670)], fill='#A34457', width=5)
    canvas.text((985, 590), 'Safety fault', font=font, fill='#A34457')
    canvas.text((65, 390), 'Any configuration / POST / diagnostic / deadline failure', font=font, fill='#A34457')
    canvas.line([(350,420),(350,610)], fill='#A34457', width=5)
    canvas.text((65, 795), 'Fault reset -> INIT while inhibited. STO release -> READY only with absent demand and explicit authorized guards.', font=font, fill='#52675D')
    canvas.text((65, 860), 'Transition specification: concept section 4.1. No automatic restart or executed state-validation claim.', font=font, fill='#52675D')
    image.save(ROOT / 'states.png')


def add_inline(paragraph, text):
    for part in re.split(r'(`[^`]+`|\*\*[^*]+\*\*)', text):
        run = paragraph.add_run(part.strip('`') if part.startswith('`') else part.strip('*') if part.startswith('**') else part)
        if part.startswith('`'):
            run.font.name = 'Consolas'
        elif part.startswith('**'):
            run.bold = True


def add_table(document, rows):
    columns = len(rows[0])
    table = document.add_table(rows=0, cols=columns)
    table.style = 'Table Grid'
    for position, values in enumerate(rows):
        cells = table.add_row().cells
        for index, value in enumerate(values):
            add_inline(cells[index].paragraphs[0], str(value))
            if position == 0:
                for run in cells[index].paragraphs[0].runs:
                    run.bold = True
        if position == 0:
            repeat = OxmlElement('w:tblHeader')
            table.rows[position]._tr.get_or_add_trPr().append(repeat)
        keep = OxmlElement('w:cantSplit')
        table.rows[position]._tr.get_or_add_trPr().append(keep)
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(3)
                for run in paragraph.runs:
                    run.font.size = Pt(9)
    document.add_paragraph()


def build_word(source, template_path, concepts):
    template = Document(template_path)
    document = Document()
    styles = document.styles.element
    for element in template.styles.element:
        matches = [existing for existing in styles if existing.tag == element.tag
                   and existing.get(qn('w:styleId')) == element.get(qn('w:styleId'))]
        for existing in matches:
            styles.remove(existing)
        styles.append(copy.deepcopy(element))
    section = document._element.body.sectPr
    document._element.body.replace(section, copy.deepcopy(template._element.body.sectPr))
    for header in document.sections:
        for reference in list(header._sectPr):
            if reference.tag in {qn('w:headerReference'), qn('w:footerReference')}:
                header._sectPr.remove(reference)
    document.core_properties.title = 'LXM18H STO Firmware ' + ('Safety Concept' if source == SC else 'SRS')
    document.core_properties.author = 'AI-assisted safety-expert; human review pending'
    document.core_properties.subject = 'Provisional v0.1; no certification claim'
    document.core_properties.version = 'v0.1'
    document.styles['Normal'].font.size = Pt(10)
    document.styles['Normal'].paragraph_format.space_after = Pt(5)
    for level in range(1, 4):
        document.styles['Heading ' + str(level)].paragraph_format.keep_with_next = True
    header = document.sections[0].header.paragraphs[0]
    header.text = 'LXM18H STO FW | PROVISIONAL v0.1 | REVIEW / APPROVAL PENDING'
    header.runs[0].font.size = Pt(8)
    footer = document.sections[0].footer.paragraphs[0]
    footer.text = 'Draft - not certification approval | Page '
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)
    for block in parse_markdown(source.read_text(encoding='utf-8')):
        if block.kind == 'heading':
            document.add_heading(str(block.value), 0 if block.meta == 1 else min(int(block.meta)-1, 3))
        elif block.kind == 'paragraph':
            value = str(block.value)
            match = re.match(r'Req\. No\.: (STO-SC_FW-\d+) \| Name: (.*?) \| History: (.*)', value)
            if match:
                add_table(document, [['Req. No.', match[1]], ['Name', match[2]], ['History', match[3]],
                                     ['SRS Link', ', '.join(concepts[match[1]])]])
            else:
                add_inline(document.add_paragraph(), value)
        elif block.kind == 'table':
            add_table(document, block.value)
        elif block.kind == 'list':
            for item in block.value:
                add_inline(document.add_paragraph(style='List Bullet' if block.meta == 'bullet' else 'List Number'), str(item))
        elif block.kind == 'code' and block.meta == 'mermaid':
            image = ROOT / ('states.png' if str(block.value).startswith('stateDiagram') else 'architecture.png')
            printable = document.sections[-1].page_width - document.sections[-1].left_margin - document.sections[-1].right_margin
            document.add_picture(str(image), width=printable)
            document.add_paragraph('Proposed concept illustration; consult the controlled Markdown diagram and evidence for exact links.')
        elif block.kind == 'code':
            document.add_paragraph(str(block.value))
    if source == SC:
        document.add_heading('Appendix: Concept to SRS Links', level=1)
        add_table(document, [['Concept element', 'Derived SRS requirements']] + [[parent, ', '.join(children)] for parent, children in concepts.items()])
    target = source.with_suffix('.docx')
    document.save(target)
    return target


def source_manifest(data):
    inputs = [DEVICE, SC, ROOT / 'requirements.json', PACKAGE / 'work-products/hardware-analysis/hardware-safety-analysis.md',
              PACKAGE / 'work-products/hardware-analysis/evidence/source_manifest.json',
              TEMPLATES / 'LXM18H_STO_SC_FW_template.docx', TEMPLATES / 'LXM18H_STO_SRS_FW_template.docx',
              PACKAGE / 'skills/safety-standard/references/iec-61508-servo-sto-map.md',
              PACKAGE / 'skills/safety-standard/references/iso-13849-servo-sto-map.md']
    save_json(ROOT / 'source_manifest.json', {'version': 'v0.1', 'historical_work_products_used': False,
              'inputs': [{'path': path.relative_to(WORKSPACE).as_posix(), 'sha256': digest(path)} for path in inputs],
              'owner_statements': data['owner_sources'], 'restricted_datasheet_copied': False})


def verify_outputs(data, freeze=False):
    rows = data['requirements']
    text = SC.read_text(encoding='utf-8')
    known_concepts = set(re.findall(r'Req\. No\.: (STO-SC_FW-\d+)', text))
    trace = json.loads((ROOT / 'traceability.json').read_text(encoding='utf-8'))
    assert known_concepts == set(trace['SC_to_SRS'])
    assert len(rows) == len({row['id'] for row in rows}) == 41
    assert trace['SRS_to_SC'] == {row['id']: [concept_id(number) for number in row['concepts']] for row in rows}
    assert trace['SC_to_SRS'] == {parent: [row['id'] for row in rows if parent in trace['SRS_to_SC'][row['id']]] for parent in known_concepts}
    hardware = (PACKAGE / 'work-products/hardware-analysis/hardware-safety-analysis.md').read_text(encoding='utf-8')
    known_sources = set(data['owner_sources']) | set(data['device_sources']) | set(data['standard_sources']) | set(re.findall(r'SCH-[A-Z0-9-]+', hardware))
    known_blockers = set(data['parameters']) | set(data['open_hardware_gaps'])
    for row in rows:
        assert row['sources'] and set(row['sources']) <= known_sources, row['id']
        assert row['blockers'] is not None and set(row['blockers']) <= known_blockers, row['id']
        assert all(row[field].strip() for field in ['name', 'statement', 'acceptance', 'verification'])
        assert 'shall' in row['statement']
        for number in row['concepts']:
            parent = concept_id(number)
            assert row['id'] in trace['SC_to_SRS'][parent]
            assert parent in trace['SRS_to_SC'][row['id']]
    assert set(data['open_hardware_gaps']) <= {blocker for row in rows for blocker in row['blockers']}
    assert all(parameter['value'] is None for parameter in data['parameters'].values())
    for source in [SC, SRS, ROOT / 'traceability.md']:
        content = source.read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)]+)\)', content):
            assert (source.parent / target).resolve().is_file(), target
    required_headings = {title for number, title in HEADINGS if '.' not in number}
    word_srs = Document(SRS.with_suffix('.docx'))
    word_concept = Document(SC.with_suffix('.docx'))
    assert required_headings <= {paragraph.text.removeprefix(paragraph.text.split(' ')[0]+' ') for paragraph in word_srs.paragraphs if paragraph.style.name.startswith('Heading')}
    requirement_tables = [table for table in word_srs.tables if table.cell(0,0).text == 'Field' and table.cell(1,0).text == 'Req. No.']
    assert len(requirement_tables) == 41
    by_id = {table.cell(1,1).text: {table.cell(index,0).text: table.cell(index,1).text for index in range(1,len(table.rows))} for table in requirement_tables}
    for row in rows:
        record = by_id[row['id']]
        assert record['Requirement'] == row['statement']
        assert record['Acceptance Criteria'] == row['acceptance']
        assert record['Verification'] == row['verification']
        assert record['SC Link'] == ', '.join(concept_id(number) for number in row['concepts'])
    concept_tables = [table for table in word_concept.tables if table.cell(0,0).text == 'Req. No.']
    assert {table.cell(0,1).text for table in concept_tables} == known_concepts
    for table in concept_tables:
        assert table.cell(3,1).text == ', '.join(trace['SC_to_SRS'][table.cell(0,1).text])
    manifest = json.loads((ROOT / 'source_manifest.json').read_text(encoding='utf-8'))
    assert all(digest(WORKSPACE / item['path']) == item['sha256'] for item in manifest['inputs'])
    alignment = []
    for source, template_name in [(SC, 'LXM18H_STO_SC_FW_template.docx'), (SRS, 'LXM18H_STO_SRS_FW_template.docx')]:
        template = Document(TEMPLATES / template_name)
        headings = [paragraph.text for paragraph in template.paragraphs if paragraph.style.name.startswith('Heading')]
        actual = re.findall(r'^#{2,4} (.+)$', source.read_text(encoding='utf-8'), re.M)
        alignment.append({'template': template_name, 'output': source.name, 'template_headings': headings, 'actual_headings': actual,
                          'adaptations': 'Legacy RZ platform, ISR, EL2/master MPU, external-watchdog and certified-library claims replaced explicitly by STM32 proposals; old timing/integrity values excluded.'})
    save_json(ROOT / 'template_alignment.json', alignment)
    pagination = {}
    for name, expected_ids in [('SC', known_concepts), ('SRS', {row['id'] for row in rows})]:
        path = ROOT / 'preview' / name / 'pages.json'
        if path.exists():
            pages = json.loads(path.read_text(encoding='utf-8-sig'))
            page_text = ' '.join(page['Text'] for page in pages)
            assert all(identifier in page_text for identifier in expected_ids)
            pagination[name] = {'page_count': len(pages), 'all_record_ids_present': True}
    if freeze:
        assert set(pagination) == {'SC', 'SRS'}, 'Read-only Word reopening and pagination required before freezing.'
    report = {'status': 'PASS', 'concept_elements': 24, 'requirements': 41, 'bidirectional_traceability': True,
              'orphan_concepts': [], 'orphan_requirements': [], 'word_record_content_parity': True,
              'templates_unchanged': True, 'source_hashes_unchanged': True, 'hardware_gaps_retained': 13,
              'open_parameter_groups': len(data['parameters']), 'device_checks': 'PASS',
              'word_reopening': pagination,
              'independent_assessment_performed': False, 'implementation_or_safety_tests_executed': False,
              'gate': 'CONDITIONAL draft review; BLOCKED safety-credit baseline/release'}
    save_json(ROOT / 'generation_validation.json', report)
    if freeze:
        outputs = [path for path in ROOT.rglob('*') if path.is_file() and path.suffix in {'.md', '.json', '.docx', '.pdf', '.png', '.emf', '.py'} and path.name != 'freeze_manifest.json']
        frozen = {'version': 'v0.1', 'status': 'Frozen for read-only assessment, not approved safety baseline',
                  'files': [{'path': path.relative_to(ROOT).as_posix(), 'sha256': digest(path)} for path in sorted(outputs)]}
        path = ROOT / 'freeze_manifest.json'
        if path.exists():
            assert json.loads(path.read_text(encoding='utf-8')) == frozen, 'Previously frozen outputs changed.'
        else:
            save_json(path, frozen)
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--freeze', action='store_true')
    args = parser.parse_args()
    data = json.loads((ROOT / 'requirements.json').read_text(encoding='utf-8'))
    if not args.verify_only:
        assert not (ROOT / 'freeze_manifest.json').exists(), 'Frozen v0.1 must not be regenerated.'
        before = {path: digest(path) for path in TEMPLATES.glob('*.docx')}
        verify_device(data)
        rows, concepts = build_trace(data)
        build_srs(data, rows)
        draw_architecture()
        draw_states()
        build_word(SC, TEMPLATES / 'LXM18H_STO_SC_FW_template.docx', concepts)
        build_word(SRS, TEMPLATES / 'LXM18H_STO_SRS_FW_template.docx', concepts)
        assert before == {path: digest(path) for path in TEMPLATES.glob('*.docx')}
        source_manifest(data)
    verify_outputs(data, args.freeze)


if __name__ == '__main__':
    main()