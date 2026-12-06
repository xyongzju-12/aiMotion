import argparse
import hashlib
import json
import re
from pathlib import Path

import fitz


OUTPUT = Path(__file__).resolve().parent
WORKSPACE = next(parent for parent in OUTPUT.parents if (parent / '.aiMotion').is_dir())
SOURCES = {
    'control': WORKSPACE / '.aiMotion/reference_base/Control_board/v3.0_0729',
    'power': WORKSPACE / '.aiMotion/reference_base/Power_board/S3',
}
SIGNALS = re.compile(r'STO|^SF_|^STM_(?:EN|BUF)|^P24S|PWM|GATE', re.I)
CONTROL_REFS = {
    'PC1', 'PC2', 'PC3', 'PC4', 'Q1', 'Q2', 'IC10', 'IC11', 'IC13',
    'IC17', 'IC19', 'IC24', 'IC52', 'IC55', 'CN8', 'CN11',
}
POWER_REFS = {'S2', 'IGBT1', 'PC8', 'PC9', 'PC10', 'PC13', 'PC14', 'PC15', 'PC16'}


def validate_report():
    graphs = {board: json.loads((OUTPUT / (board + '_graph.json')).read_text(encoding='utf-8')) for board in SOURCES}
    components = {board: {item['ref']: item for item in graph['components']} for board, graph in graphs.items()}
    checked = []
    expected = {
        'IC10': {'1': 'STO1_EN', '19': 'SF_MCU1_EN', '20': 'P5M_STO'},
        'IC11': {'1': 'STO2_EN', '19': 'SF_MCU2_EN', '20': 'P5M'},
        'IC13': {'5': 'P5M_STO', '2': '0VM'},
        'IC24': {'7': 'STM_BUF_TEST_FB_1', '10': 'STM_BUF_TEST_1', '12': 'STM_BUF_TEST_FB_2',
                 '14': 'STM_BUF_TEST_2', '15': 'P5M_STO_DET2', '16': 'P3.3M_DET2', '17': 'P5M_DET2',
                 '19': 'STM_STO1_TEST', '21': 'STM_STO2_TEST', '22': 'STO1_TEST_FB', '23': 'STO2_TEST_FB',
                 '28': 'P5M_STO_DET', '29': 'P5M_DET', '30': 'STM_EN_1', '31': 'STM_EN_2'},
        'IC52': {'5': 'P5M_STO', '1': 'P5M_DET', '6': 'P5M_DET'},
        'IC55': {'5': 'P5M', '1': 'P5M_STO_DET', '6': 'P5M_STO_DET'},
    }
    for reference, pins in expected.items():
        actual = {pin['pin']: pin for pin in components['control'][reference]['pins']}
        for number, net in pins.items():
            assert net in actual[number]['nets'], (reference, number, net)
            checked.append({'board': 'control', 'component': reference, 'pin': number, 'net': net, 'pst_source_lines': actual[number]['source_lines']})

    def pin_nets(board, reference, number):
        return next(pin['nets'] for pin in components[board][reference]['pins'] if pin['pin'] == str(number))

    def resistor_nets(board, reference):
        return {net for pin in components[board][reference]['pins'] for net in pin['nets']}

    pwm = []
    connector_positions = {'UH': 15, 'UL': 16, 'VH': 17, 'VL': 18, 'WH': 19, 'WL': 20}
    for index, suffix in enumerate(['UH', 'VH', 'WH', 'UL', 'VL', 'WL']):
        first_input = pin_nets('control', 'IC10', 2 + index)[0]
        between = pin_nets('control', 'IC10', 18 - index)[0]
        assert pin_nets('control', 'IC11', 2 + index) == [between]
        second_output = pin_nets('control', 'IC11', 18 - index)[0]
        assert {first_input, 'GPIO_PWM_' + suffix} <= resistor_nets('control', 'R' + str(474 + index))
        assert {second_output, 'PWM_' + suffix} <= resistor_nets('control', 'R' + str(462 + index))
        position = connector_positions[suffix]
        assert pin_nets('control', 'CN8', position) == ['PWM_' + suffix]
        assert pin_nets('power', 'S2', position) == ['CTL_PWM_' + suffix]
        pwm.append({'signal': suffix, 'CN8_S2_pin_position': position, 'IC10_input_net': first_input, 'IC10_output_IC11_input_net': between, 'IC11_output_net': second_output, 'physical_mating_verified': False})
    manifest = json.loads((OUTPUT / 'source_manifest.json').read_text(encoding='utf-8'))
    for source in manifest['sources']:
        assert 'history' not in source['path'].lower()
        assert digest(WORKSPACE / source['path']) == source['sha256']
    report = OUTPUT.parent / 'hardware-safety-analysis.md'
    text = report.read_text(encoding='utf-8')
    expected_ids = ['SCH-STO-A-001', 'SCH-STO-B-001', 'SCH-PWM-001', 'SCH-LINK-001', 'SCH-DRV-001',
                    'SCH-DIAG-A-001', 'SCH-DIAG-B-001', 'SCH-BUF-A-001', 'SCH-BUF-B-001', 'SCH-MCU-001',
                    'SCH-SUP-D01', 'SCH-SUP-D02', 'SCH-SUP-A01', 'SCH-CCF-001', 'SCH-CCF-002', 'SCH-CCF-003', 'SCH-CARD-001']
    for path_id in expected_ids:
        assert '| ' + path_id + ' |' in text, path_id
    save_json(OUTPUT / 'evidence_checks.json', {'status': 'PASS', 'pin_checks': checked, 'PWM_chain_checks': pwm,
              'path_ids': expected_ids, 'source_hashes_unchanged': True, 'historical_inputs_used': False,
              'limitation': 'Machine checks establish connectivity consistency, not electrical behavior or safety credit.'})
    links = re.findall(r'\]\(([^)]+)\)', text)
    for target in links:
        assert (report.parent / target.split('#')[0]).is_file(), target
    diagrams = re.findall(r'```mermaid\s+(.*?)```', text, re.S)
    assert len(diagrams) == 6
    for diagram in diagrams:
        assert diagram.startswith('flowchart LR')
        assert len(set(re.findall(r'\b([A-Za-z][A-Za-z0-9]*)\["', diagram))) <= 15
    assert 'PDF-partial' in text and 'CONDITIONAL' in text
    print('PASS:', len(checked), 'pin checks, six PWM chains and connector correspondences,', len(expected_ids),
          'evidence paths,', len(links), 'report links, six bounded Mermaid diagrams, unchanged source hashes.')


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def main():
    inventory = []
    excerpts = {}
    page_index = {}
    for board, folder in SOURCES.items():
        graph_path = OUTPUT / (board + '_graph.json')
        graph = json.loads(graph_path.read_text(encoding='utf-8'))
        assert graph['stats']['net_count'] == len(graph['nets'])
        assert graph['stats']['component_count'] == len(graph['components'])
        assert graph['stats']['component_pin_count'] == len(graph['component_pins'])
        nets = {net['name']: net for net in graph['nets']}
        components = {component['ref']: component for component in graph['components']}
        selected = {name for name in nets if SIGNALS.search(name)}
        focused = set(CONTROL_REFS) if board == 'control' else set(POWER_REFS)
        for name in selected:
            focused.update(node['component'] for node in nets[name]['nodes'] if not re.match(r'^(?:R|C|L)\d+$', node['component']))
        for reference in tuple(focused):
            for pin in components.get(reference, {}).get('pins', []):
                selected.update(pin['nets'])
        entries = []
        for name in sorted(selected):
            net = nets[name]
            entries.append({
                'name': name,
                'total_nodes': len(net['nodes']),
                'nodes': [{key: node.get(key) for key in ('component', 'pin', 'pin_label', 'source_line', 'design_page')} for node in net['nodes']],
            })
        excerpts[board] = {
            'stats': graph['stats'],
            'graph_sha256': digest(graph_path),
            'nets': entries,
            'components': [components[reference] for reference in sorted(focused) if reference in components],
            'warnings': graph['warnings'],
        }
        if board == 'control':
            assert 'STM32C031K4U6' in components['IC24']['part_name']
            assert any(node['component'] == 'IC24' and node['pin'] == '19' for node in nets['STM_STO1_TEST']['nodes'])
            assert any(node['component'] == 'IC24' and node['pin'] == '21' for node in nets['STM_STO2_TEST']['nodes'])
        pdf_path = next(folder.glob('*.pdf'))
        for path in sorted(folder.rglob('*')):
            if path.is_file() and (path.name in {'pstxnet.dat', 'pstxprt.dat', 'pstchip.dat', 'netlist.log'} or path == pdf_path):
                inventory.append({'board': board, 'path': path.relative_to(WORKSPACE).as_posix(), 'bytes': path.stat().st_size, 'sha256': digest(path)})
        with fitz.open(pdf_path) as document:
            pages = []
            for index, page in enumerate(document):
                text = page.get_text()
                candidate = bool(re.search(r'\bSTO\b|\bSTO[12]_EN\b|\bSTM32C031\w*\b|P5M_STO|\bSF_MCU|\bPWM|GATE', text, re.I))
                if board == 'power':
                    candidate = candidate or index == 6 or bool(re.search(r'ISO585|ACPL|FOD|\bS2\b', text, re.I))
                record = {'page': index + 1, 'width': page.rect.width, 'height': page.rect.height, 'safety_candidate': candidate, 'leading_text': text[:400]}
                if candidate:
                    stem = board + '-page-' + str(index + 1).zfill(2)
                    image_path = OUTPUT / (stem + '.png')
                    page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False).save(image_path)
                    (OUTPUT / (stem + '.txt')).write_text(text, encoding='utf-8')
                    record['image'] = image_path.name
                    record['text'] = stem + '.txt'
                pages.append(record)
            page_index[board] = {'pdf': pdf_path.relative_to(WORKSPACE).as_posix(), 'page_count': len(document), 'pages': pages}
        print(board, 'graph validated;', len(entries), 'selected nets;', len(excerpts[board]['components']), 'focused components;', 'rendered pages:', [record['page'] for record in pages if record['safety_candidate']])
    parser = WORKSPACE / '.aiMotion/agent/function-safety-agent/skills/safety-sch-analyzer/scripts/parse_orcad_pst_netlist.py'
    save_json(OUTPUT / 'source_manifest.json', {'parser': parser.relative_to(WORKSPACE).as_posix(), 'parser_sha256': digest(parser), 'sources': inventory})
    save_json(OUTPUT / 'safety_excerpts.json', excerpts)
    save_json(OUTPUT / 'pdf_page_index.json', page_index)
    print('PASS: parsed counts, MCU identity, test-output pins, source hashes and PDF renders.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--validate-report', action='store_true')
    args = parser.parse_args()
    if args.validate_report:
        validate_report()
    else:
        main()