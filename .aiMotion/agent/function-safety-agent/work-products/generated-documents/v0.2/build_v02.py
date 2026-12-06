import argparse
import copy
import importlib.util
import json
import re
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'v0.1'
SC = ROOT / 'LXM18H_STO_SC_FW_v0.2.md'
SRS = ROOT / 'LXM18H_STO_SRS_FW_v0.2.md'
spec = importlib.util.spec_from_file_location('v01_renderer', BASE / 'build_v01.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
renderer.ROOT, renderer.SC, renderer.SRS = ROOT, SC, SRS

FINDINGS = [
    {'id': 'FSA-STO-001', 'severity': 'Major', 'title': 'Incomplete STO Input Contract',
     'sections': ['SC 2.1', 'SRS 2.2/3.2/7'], 'concepts': ['001', '024'],
     'requirements': ['STO-SRS_FW-S-001', 'STO-SRS_FW-S-002', 'STO-SRS_FW-NS-002', 'STO-SRS_FW-S-017'],
     'evidence_ids': ['EVD-INPUT'], 'owner': 'System / Hardware',
     'action': 'Add a controlled external STO input-contract requirement and an approval gate; do not place firmware filtering in the hardware demand-response path.',
     'closure': 'Approved interface specification, requirement links and boundary/fault test procedures.',
     'impact': 'Explicit external demand interface; safety manual and V&V boundary cases. No changed electrical behavior or invented voltage/timing values.'},
    {'id': 'FSA-STO-002', 'severity': 'Major', 'title': 'Diagnostic Interval Feasibility Unresolved',
     'sections': ['SC 4.5/4.6', 'SRS 4.2'], 'concepts': ['015', '016', '011'],
     'requirements': ['STO-SRS_FW-DIAG-001', 'STO-SRS_FW-DIAG-002', 'STO-SRS_FW-DIAG-003', 'STO-SRS_FW-DIAG-004', 'STO-SRS_FW-DIAG-005', 'STO-SRS_FW-DIAG-011', 'STO-SRS_FW-DIAG-017'],
     'evidence_ids': ['EVD-DTI'], 'owner': 'Firmware / FMEDA / V&V',
     'action': 'Specify a per-fault state/test/deadline matrix and inhibited-before-expiry constraint. Keep RUN injection prohibited until approved and validated; do not substitute a longer DTI.',
     'closure': 'Approved test envelope, fault-specific interval analysis, WCET and worst-case target traces.',
     'impact': 'READY duration and state guards, scheduler/watchdog, fault accumulation, FMEDA diagnostic credit and timing V&V. No diagnostic credit gained.'},
    {'id': 'FSA-STO-003', 'severity': 'Major', 'title': 'Final Inhibition and Variant Evidence Missing',
     'sections': ['SC 4.7', 'SRS 4.1/4.3/4.2/5'], 'concepts': ['017', '007', '021'],
     'requirements': ['STO-SRS_FW-S-005', 'STO-SRS_FW-S-006', 'STO-SRS_FW-DIAG-016', 'STO-SRS_FW-FFI-005'],
     'evidence_ids': ['EVD-VARIANT', 'EVD-FINAL'], 'owner': 'Hardware / System / V&V',
     'action': 'Link the approved assembly and final-gate evidence separately to inhibition requirements; retain unknown driver, bias, mating and card-authority states as blockers.',
     'closure': 'Released BOM, continuity records, authority truth tables and drive-level fault results.',
     'impact': 'Final shutoff, reset, optional-card authority, FTA/DFA and drive-level V&V. No fitted variant or safe torque result inferred.'},
    {'id': 'FSA-STO-004', 'severity': 'Major', 'title': 'Allocation and Standards Records Outstanding',
     'sections': ['SC 1.2/2.2.2', 'SRS 2.1'], 'concepts': ['002', '022'],
     'requirements': ['STO-SRS_FW-S-008'], 'evidence_ids': ['EVD-ALLOCATION', 'EVD-STANDARDS'], 'owner': 'FSM / System',
     'action': 'Retain the owner-confirmed SC 2 allocation and identify missing allocation scope/restrictions, standards editions, EN adoption and software/validation tailoring records.',
     'closure': 'Allocation record, scope reconciliation, standards register and reviewed software/validation tailoring.',
     'impact': 'Lifecycle and safety-case applicability, not a reallocation to SC 3. SIL 3 / PL e remain targets; topic guidance is not exact-clause compliance.'},
    {'id': 'FSA-STO-005', 'severity': 'Major', 'title': 'Integrity and Validation Evidence Outstanding',
     'sections': ['SC 3.7/6.3', 'SRS 6/4.2'], 'concepts': ['010', '023', '003'],
     'requirements': ['STO-SRS_FW-S-016', 'STO-SRS_FW-DIAG-005', 'STO-SRS_FW-DIAG-014', 'STO-SRS_FW-DIAG-015'],
     'evidence_ids': ['EVD-INTEGRITY', 'EVD-VALIDATION'], 'owner': 'FMEDA / Hardware / V&V',
     'action': 'Separate planned verification cases from executed evidence; keep IEC DC/SFF/PFH and PL e calculations, shared-resource/fan DFA and fault/environmental validation as release gates.',
     'closure': 'Reviewed calculations, mission assumptions, DFA/CCF evidence and trace-linked fault/timing/environmental results.',
     'impact': 'FMEDA/PFH/DC, FTA/DFA, PL evidence and safety case. No quantitative safety value or test result introduced.'},
    {'id': 'FSA-STO-006', 'severity': 'Minor', 'title': 'Requirement Ownership Missing',
     'sections': ['SC 6.2', 'All SRS records'], 'concepts': ['022'],
     'requirements': ['ALL'], 'evidence_ids': ['EVD-OWNERS'], 'owner': 'FSM',
     'action': 'Assign proposed accountable owner and approval-owner roles to every requirement; require human review of ownership rather than declaring assignment approved.',
     'closure': 'Reviewed ownership register reflected consistently in the SRS and registry.',
     'impact': 'Lifecycle responsibility and verification ownership. Ownership fields are completed at draft level; finding closure awaits human confirmation.'},
]


def check_v01():
    frozen = json.loads((BASE / 'freeze_manifest.json').read_text(encoding='utf-8'))
    for item in frozen['files']:
        assert renderer.digest(BASE / item['path']) == item['sha256'], item['path']
    return len(frozen['files'])


def new_requirements():
    return [
        {'id': 'STO-SRS_FW-S-017', 'name': 'Controlled external STO input contract', 'section': '3.2', 'concepts': ['001', '024'],
         'sources': ['FSA-STO-001', 'SCH-STO-A-001', 'SCH-STO-B-001', 'STD-STO'],
         'statement': 'The system safety owner shall approve and version the external STO input contract before interface validation or safety-credit release, defining each channel demand polarity, valid electrical levels and tolerances, invalid-level behavior, allowed controller test pulses, response-time measurement endpoints, wiring fault assumptions and any channel-discrepancy policy; any filtering or pulse policy shall preserve the independent hardware demand-response bound and shall not require IC24 or ordinary communication to execute.',
         'rationale': 'Physical pin assignments alone do not define what constitutes a valid demand or permitted external-controller stimulus.',
         'acceptance': 'A reviewed STO_INPUT_CONTRACT record references every listed field and approved value/policy; unsupported pulses, missing fields, unapproved limits or unsafe hardware filtering block acceptance. Test procedures cover each electrical boundary, de-energized/open/short/cross-channel demand, permitted and forbidden pulses and any approved discrepancy policy, with T_STO_MAX endpoints and uncertainty. Document inspection and actual interface validation are separate results.',
         'verification': 'System/interface specification and circuit review; calibrated input/pulse and wiring-fault drive tests.',
         'blockers': ['HW-G03', 'HW-G04', 'T_STO_MAX', 'STO_INPUT_CONTRACT', 'VARIANT']},
        {'id': 'STO-SRS_FW-DIAG-017', 'name': 'Diagnostic mode feasibility and pre-expiry inhibition', 'section': '4.2', 'concepts': ['011', '015', '016'],
         'sources': ['FSA-STO-002', 'STD-IEC2', 'STD-IEC3', 'STD-ISO'],
         'statement': 'For each potentially credited diagnostic, the design shall specify allowed states, stimulus, expected observations, worst-case duration, maximum DTI_i and safe reaction; if a required test cannot execute in READY, firmware shall prevent or terminate operation early enough to establish validated inhibition before the diagnostic freshness limit expires, including execution/preemption and inhibition propagation, and shall latch a fault when the required deadline or result is not met. Active RUN injection shall remain prohibited until its TEST_ENVELOPE and timing safety are approved and validated; diagnostic intervals shall not be extended merely to enable operation.',
         'rationale': 'Inhibited-only active tests do not by themselves demonstrate coverage during sustained READY. The restriction must not create an unlimited latent-fault interval.',
         'acceptance': 'The approved per-fault mode/timing matrix demonstrates each permitted READY duration and pre-expiry margin under worst-case interference. Prolonged READY, unavailable test windows, missed stimuli, stale results and failed inhibit propagation never produce an accepted diagnostic pass or unauthorized release. Missing DTI_i, margin or validated inhibition evidence blocks release and diagnostic credit; coverage remains pending until linked fault results pass.',
         'verification': 'Mode/fault and schedulability analysis, state/unit tests, worst-case prolonged-READY and deadline fault-injection traces.',
         'blockers': ['HW-G04', 'HW-G05', 'HW-G06', 'DTI_i', 'T_FAULT_MAX', 'T_SAMPLE_MAX', 'T_COMM_MAX', 'TEST_ENVELOPE', 'VARIANT']},
        {'id': 'STO-SRS_FW-NS-005', 'name': 'Requirement ownership and approval responsibility', 'section': '7', 'concepts': ['022', '023'],
         'sources': ['FSA-STO-006', 'STD-IEC3', 'STD-ISO'],
         'statement': 'Every safety requirement shall identify an accountable owner role, an approval-owner role and assignment status, retained consistently in the registry, SRS and traceability. Proposed AI assignments shall not be treated as human-confirmed ownership, verification independence or release approval.',
         'rationale': 'Parameter approval owners are not a substitute for requirement responsibility and evidence acceptance authority.',
         'acceptance': 'All requirement records have nonempty owner and approval-owner roles; an FSM-reviewed register confirms those assignments and records required independent verification responsibility. Unconfirmed assignments remain explicit ownership/release blockers, and changing owners cannot remove a technical safety obligation.',
         'verification': 'FSM ownership-register review and SRS/registry/trace consistency inspection.',
         'blockers': []},
    ]


def owner_role(row):
    if row['id'].startswith('STO-SRS_FW-DIAG-'):
        return 'Hardware / V&V' if row['id'].endswith(('014', '015', '016')) else 'Firmware / V&V'
    if row['id'].startswith('STO-SRS_FW-FFI-'):
        return 'Hardware / Firmware' if row['id'].endswith('005') else 'Firmware'
    if row['id'].startswith('STO-SRS_FW-NS-'):
        return 'FSM / Safety Manual' if row['id'].endswith('002') else 'FSM'
    return {'001': 'System / V&V', '002': 'Hardware / V&V', '003': 'System / V&V',
            '004': 'FMEDA / Firmware / V&V', '008': 'FSM / System', '009': 'Firmware / Hardware',
            '010': 'Firmware / Hardware', '015': 'FSM / Firmware', '016': 'FMEDA / V&V',
            '017': 'System / Hardware'}.get(row['id'].rsplit('-', 1)[1], 'Firmware')


def build_registry():
    data = json.loads((BASE / 'requirements.json').read_text(encoding='utf-8'))
    data['version'] = 'v0.2'
    data['status'] = 'PROVISIONAL DESIGN REVISION - human review, implementation and validation pending'
    data['assessment_sources'] = {finding['id']: '06 assessor-role finding snapshot: assessor_findings_v0.1.md; ' + finding['title'] for finding in FINDINGS}
    data['parameters']['STO_INPUT_CONTRACT'] = {'value': None, 'unit': 'approved specification identifier', 'owner': 'System / Hardware',
                                               'meaning': 'Demand polarity, levels/tolerances, invalid-input and test-pulse policy, endpoints, wiring/discrepancy assumptions.'}
    data['requirements'] += new_requirements()
    evidence = {}
    for finding in FINDINGS:
        for identifier in finding['evidence_ids']:
            evidence[identifier] = {'finding_id': finding['id'], 'owner': finding['owner'], 'status': 'OPEN - required evidence not supplied',
                                    'required_closure_evidence': finding['closure'], 'actual_evidence': [], 'approval': None}
    data['closure_evidence'] = evidence
    for row in data['requirements']:
        row['owner'] = owner_role(row)
        row['approval_owner'] = 'FSM / System safety owner'
        row['owner_assignment_status'] = 'Proposed - human confirmation pending'
        row['finding_ids'] = []
        row['closure_evidence_ids'] = []
        for finding in FINDINGS:
            if 'ALL' in finding['requirements'] or row['id'] in finding['requirements']:
                row['finding_ids'].append(finding['id'])
                row['closure_evidence_ids'] += finding['evidence_ids']
                row['blockers'] += [finding['id']] + finding['evidence_ids']
                if finding['id'] == 'FSA-STO-001':
                    row['blockers'].append('STO_INPUT_CONTRACT')
        row['blockers'] = list(dict.fromkeys(row['blockers']))
    renderer.save_json(ROOT / 'requirements.json', data)
    return data


def build_concept():
    text = (BASE / 'LXM18H_STO_SC_FW_v0.1.md').read_text(encoding='utf-8')
    text = text.replace('Version: v0.1 |', 'Version: v0.2 |', 1)
    text = text.replace('Review: pending independent safety-assessor review.', 'Review: revised after the 06 assessor-role findings; independent human and v0.2 review pending.', 1)
    text = text.replace('This architecture is ready for SRS derivation and independent challenge as a **provisional v0.1 draft**.',
                        'This revised architecture and companion SRS are ready for further challenge as **provisional v0.2 drafts**; all six finding closures remain pending.')
    additions = [
        ('### 2.2 Description for Function Block', 'FSA-STO-001 / CHG-001: S-017 adds the controlled external STO input contract. Demand polarity, electrical limits/tolerances, invalid-input behavior, external test pulses, endpoints, wiring faults and discrepancy policy remain unapproved. STO_INPUT_CONTRACT and EVD-INPUT are OPEN. Hardware demand response must not depend on firmware filtering or status traffic; validate any proposed pulse policy against T_STO_MAX.'),
        ('### 2.3 Module Reliability Block Diagram', 'FSA-STO-004 / CHG-004: EVD-ALLOCATION and EVD-STANDARDS separately require the supplied SC 2 allocation decision scope/restrictions and controlled normative editions/EN adoption/software-validation tailoring. Owner-confirmed SC 2 is retained without silently substituting SC 3. No actual record or exact-clause compliance is invented.'),
        ('## 4. Software Design', 'FSA-STO-005 / CHG-005: EVD-INTEGRITY and EVD-VALIDATION are separate missing-evidence gates for IEC DC/SFF/PFH and PL e calculations, mission assumptions, shared-resource/fan DFA and executed validation. VV identifiers remain planned cases, not passing results. The fault/coverage matrix is required work, not a completed FMEDA.'),
        ('### 4.6 Timing Analysis: WCET and Diagnostic Interval', 'FSA-STO-002 / CHG-002: DIAG-017 requires a fault-specific state/stimulus/observation/DTI/WCET/reaction matrix. For tests unavailable in READY, approved operation must be prevented or terminated with enough margin to achieve validated inhibition before freshness expires, accounting for worst-case preemption and propagation. Missed completion or a failed result enters FAULT_LATCHED. This proposed strategy is not demonstrated feasibility; EVD-DTI remains OPEN and all credit stays pending. Do not authorize active RUN injection or extend DTI to avoid a blocker.'),
        ('### 4.8 Sub-Module: Self-Test Measures', 'FSA-STO-003 / CHG-003: EVD-VARIANT and EVD-FINAL are separately required for assembled BOM/connector continuity and actual final-gate outcomes under OE/bias/card-authority/reset/partial-supply faults. Unknown variants remain inhibited by the proposed release policy. A commanded OE2 or a test-bit pass does not establish an accepted safety function.'),
        ('Req. No.: STO-SC_FW-023', 'FSA-STO-006 / CHG-006: Every SRS requirement now has a proposed owner, approval owner and assignment status. NS-005 requires FSM confirmation and consistency across the SRS/registry/trace. EVD-OWNERS remains OPEN; no human assignment, review independence or release approval is inferred from generated fields.'),
    ]
    for anchor, addition in additions:
        assert text.count(anchor) == 1, anchor
        text = text.replace(anchor, addition + '\n\n' + anchor, 1)
    text += '\n## 8. v0.2 Finding Responses and Release Gate\n\nSee [finding_responses.md](finding_responses.md), [change_table.md](change_table.md) and [closure_evidence.json](closure_evidence.json). All six findings remain OPEN pending required closure evidence and reviewer acceptance. Proposed owner fields and added requirements are document corrections, not evidence closure. All original HW-G01 through HW-G13 and all twelve original parameter groups remain open, plus STO_INPUT_CONTRACT. Frozen v0.1 is preserved. SIL 3 / PL e remain targets and the owner-confirmed SC 2 allocation is unchanged. No implementation, test execution or certification is claimed.\n'
    SC.write_text(text, encoding='utf-8')


def build_trace_and_srs(data):
    rows, concepts = renderer.build_trace(data)
    renderer.build_srs(data, rows)
    content = SRS.read_text(encoding='utf-8')
    content = content.replace('Version: v0.1 |', 'Version: v0.2 |', 1)
    content = content.replace('(LXM18H_STO_SC_FW_v0.1.md)', '(LXM18H_STO_SC_FW_v0.2.md)')
    content = content.replace('v0.1 fresh derivation', 'v0.1 retained normative text; v0.2 finding links and proposed ownership')
    for row in rows:
        old = '| Req. No. | ' + row['id'] + ' |'
        fields = [('Owner', row['owner']), ('Approval Owner', row['approval_owner']), ('Owner Assignment Status', row['owner_assignment_status']),
                  ('Finding IDs', ', '.join(row['finding_ids'])), ('Closure Evidence IDs', ', '.join(row['closure_evidence_ids']))]
        content = content.replace(old, old + '\n' + '\n'.join('| ' + name + ' | ' + value + ' |' for name, value in fields), 1)
        if row['id'] in {item['id'] for item in new_requirements()}:
            start = content.index(old)
            end = content.find('\n\n', start)
            segment = content[start:end].replace('v0.1 retained normative text; v0.2 finding links and proposed ownership', 'v0.2 initial addition responding to ' + ', '.join(row['finding_ids']))
            content = content[:start] + segment + content[end:]
    content += '\n## 9. v0.2 Response and Closure Ledger\n\nSee [finding_responses.md](finding_responses.md), [change_table.md](change_table.md) and [closure_evidence.json](closure_evidence.json). All six finding statuses are OPEN; no actual evidence or approval has been supplied. Proposed owner assignment is not confirmation. All original 41 requirements are retained without weakening their statements, acceptance or verification; three additional requirements strengthen the contract, diagnostic feasibility and ownership obligations.\n'
    SRS.write_text(content, encoding='utf-8')
    trace_path = ROOT / 'traceability.md'
    trace_text = trace_path.read_text(encoding='utf-8').replace('# v0.1 Bidirectional Traceability', '# v0.2 Bidirectional Traceability', 1)
    trace_text += '\n## Ownership, Finding and Evidence Links\n\n| Requirement | Proposed owner | Finding IDs | Required evidence IDs |\n|---|---|---|---|\n'
    trace_text += '\n'.join('| ' + ' | '.join([row['id'], row['owner'], ', '.join(row['finding_ids']), ', '.join(row['closure_evidence_ids'])]) + ' |' for row in rows)
    trace_text += '\n\nOwner approval role for all records: FSM / System safety owner; human confirmation pending. All finding and evidence links are OPEN. Assessment-source IDs are defined in [assessor_findings_v0.1.md](assessor_findings_v0.1.md).\n'
    trace_path.write_text(trace_text, encoding='utf-8')
    trace = json.loads((ROOT / 'traceability.json').read_text(encoding='utf-8'))
    trace['assessment_sources'] = data['assessment_sources']
    trace['closure_evidence'] = data['closure_evidence']
    renderer.save_json(ROOT / 'traceability.json', trace)
    return concepts


def build_responses(data):
    records = []
    changes = []
    lines = ['# v0.2 Design-Side Finding Responses', '', 'Date: 2026-10-08 | Role: safety-expert | Status: PROVISIONAL; human review and evidence closure pending', '',
             'Original findings are retained separately in [assessor_findings_v0.1.md](assessor_findings_v0.1.md). This is a response to the same-AI assessor-role pass, not organizationally independent review or certification. All six positions are Accepted; all six finding statuses remain Open.', '']
    for index, finding in enumerate(FINDINGS, 1):
        affected = [row['id'] for row in data['requirements']] if 'ALL' in finding['requirements'] else finding['requirements']
        change = 'CHG-' + str(index).zfill(3)
        record = dict(finding, requirements=affected, position='Accepted', finding_status='Open',
                      document_correction_status='Draft correction generated; review pending', closure_status='Not closed', change_ids=[change],
                      actual_closure_evidence=[], reviewer_acceptance=None,
                      normative_text='Original 41 normative statements, acceptance criteria and verification methods unchanged; additive requirements and blockers only.')
        records.append(record)
        changes.append({'id': change, 'finding_id': finding['id'], 'sections': finding['sections'], 'concept_ids': ['STO-SC_FW-' + number for number in finding['concepts']],
                        'requirement_ids': affected, 'change': finding['action'], 'closure_evidence_ids': finding['evidence_ids'], 'status': 'Proposed correction; finding Open'})
        lines += ['## ' + finding['id'] + ' - ' + finding['title'], '',
                  '- Position: Accepted. Severity retained: ' + finding['severity'] + '. Finding status: Open.',
                  '- Evidence and rationale: original finding snapshot; frozen v0.1 sections ' + ', '.join(finding['sections']) + '. Missing project evidence is not replaced by standards topic guidance.',
                  '- Corrective action: ' + finding['action'], '- Proposed owner: ' + finding['owner'] + '; human assignment confirmation pending.',
                  '- Affected requirements: ' + ', '.join(affected) + '.', '- Affected concept sections: ' + ', '.join(finding['sections']) + '.',
                  '- Impact: ' + finding['impact'], '- Change link: ' + change + ' in [change_table.md](change_table.md); exact additive requirement text is in [the SRS](LXM18H_STO_SRS_FW_v0.2.md).',
                  '- Required closure evidence: ' + finding['closure'], '- Remaining blockers: ' + ', '.join(finding['evidence_ids']) + ' and associated requirement blockers.',
                  '- Verification/closure plan: owner produces controlled evidence, V&V records actual results, and an authorized reviewer accepts closure. Evidence fields and reviewer acceptance are currently empty.', '']
    lines += ['## Residual Risks and Gate', '', 'All original hardware gaps and parameter approvals remain open. Diagnostic safety credit, fitted hardware safe-state behavior and IEC/PL integrity remain unsubstantiated. The revision is ready only for further design/assessor challenge; safety-credit baseline, implementation release and certification remain BLOCKED.', '']
    renderer.save_json(ROOT / 'finding_responses.json', {'version': 'v0.2', 'source_snapshot': 'assessor_findings_v0.1.md', 'responses': records})
    renderer.save_json(ROOT / 'change_table.json', {'version': 'v0.2', 'changes': changes})
    renderer.save_json(ROOT / 'closure_evidence.json', data['closure_evidence'])
    (ROOT / 'finding_responses.md').write_text('\n'.join(lines), encoding='utf-8')
    change_lines = ['# v0.1 to v0.2 Change Table', '', 'No original requirement removed or weakened; original acceptance/verification retained. New requirements: S-017, DIAG-017, NS-005. Owners are proposed. All findings remain Open.', '',
                    '| Change ID | Finding | SC / SRS sections | Requirement IDs | Additive change | Evidence still required |', '|---|---|---|---|---|---|']
    for change in changes:
        change_lines.append('| ' + ' | '.join([change['id'], change['finding_id'], ', '.join(change['sections']), ', '.join(change['requirement_ids']), change['change'], ', '.join(change['closure_evidence_ids'])]) + ' |')
    (ROOT / 'change_table.md').write_text('\n'.join(change_lines) + '\n', encoding='utf-8')


def build_word_and_manifest(data, concepts):
    renderer.verify_device(data)
    renderer.draw_architecture()
    renderer.draw_states()
    for filename, title in [('architecture.png', 'Safety Concept v0.2 | Hardware paths + proposed MCU supervision'), ('states.png', 'Proposed safety state authority | v0.2')]:
        with renderer.Image.open(ROOT / filename) as image:
            canvas = renderer.ImageDraw.Draw(image)
            canvas.rectangle((0, 0, image.width, 110), fill='#F4F7F5')
            font = renderer.ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 44)
            canvas.text((55, 28), title, font=font, fill='#182C25')
            image.save(ROOT / filename)
    for source, name in [(SC, 'LXM18H_STO_SC_FW_template.docx'), (SRS, 'LXM18H_STO_SRS_FW_template.docx')]:
        output = renderer.build_word(source, renderer.TEMPLATES / name, concepts)
        document = Document(output)
        document.core_properties.version = 'v0.2'
        document.core_properties.subject = 'Provisional v0.2; findings Open; no certification claim'
        document.sections[0].header.paragraphs[0].text = 'LXM18H STO FW | PROVISIONAL v0.2 | REVIEW / APPROVAL PENDING'
        document.save(output)
    renderer.source_manifest(data)
    path = ROOT / 'source_manifest.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['version'] = 'v0.2'
    manifest['derived_from'] = 'Frozen generated-documents/v0.1; not work-products -history'
    manifest['inputs'] += [{'path': source.relative_to(renderer.WORKSPACE).as_posix(), 'sha256': renderer.digest(source)} for source in [BASE / 'freeze_manifest.json', BASE / 'requirements.json', BASE / 'build_v01.py', ROOT / 'assessor_findings_v0.1.md', Path(__file__).resolve()]]
    renderer.save_json(path, manifest)


def verify(freeze=False):
    count = check_v01()
    original = json.loads((BASE / 'requirements.json').read_text(encoding='utf-8'))
    data = json.loads((ROOT / 'requirements.json').read_text(encoding='utf-8'))
    by_id = {row['id']: row for row in data['requirements']}
    assert len(by_id) == len(data['requirements']) == 44
    for row in original['requirements']:
        revised = by_id[row['id']]
        for field in ['id', 'name', 'section', 'concepts', 'sources', 'statement', 'rationale', 'acceptance', 'verification']:
            assert revised[field] == row[field], (row['id'], field)
        assert set(row['blockers']) <= set(revised['blockers']), row['id']
    assert all(data['parameters'][name] == value for name, value in original['parameters'].items())
    assert data['open_hardware_gaps'] == original['open_hardware_gaps']
    assert data['owner_sources'] == original['owner_sources']
    assert all(parameter['value'] is None for parameter in data['parameters'].values())
    sources = set(data['owner_sources']) | set(data['device_sources']) | set(data['standard_sources']) | set(data['assessment_sources'])
    hardware = (renderer.PACKAGE / 'work-products/hardware-analysis/hardware-safety-analysis.md').read_text(encoding='utf-8')
    sources |= set(re.findall(r'SCH-[A-Z0-9-]+', hardware))
    blockers = set(data['parameters']) | set(data['open_hardware_gaps']) | set(data['assessment_sources']) | set(data['closure_evidence'])
    trace = json.loads((ROOT / 'traceability.json').read_text(encoding='utf-8'))
    forward = {row['id']: ['STO-SC_FW-' + number for number in row['concepts']] for row in data['requirements']}
    assert trace['SRS_to_SC'] == forward
    assert trace['SC_to_SRS'] == {parent: [identifier for identifier, parents in forward.items() if parent in parents] for parent in trace['SC_to_SRS']}
    assert set(trace['SC_to_SRS']) == {'STO-SC_FW-' + str(number).zfill(3) for number in range(1, 25)}
    assert all(trace['SC_to_SRS'].values())
    word = Document(SRS.with_suffix('.docx'))
    tables = [table for table in word.tables if table.cell(0, 0).text == 'Field' and table.cell(1, 0).text == 'Req. No.']
    records = {table.cell(1, 1).text: {row.cells[0].text: row.cells[1].text for row in table.rows[1:]} for table in tables}
    assert len(records) == 44
    trace_rows = {row['id']: row for row in trace['requirements']}
    for row in data['requirements']:
        assert set(row['sources']) <= sources and set(row['blockers']) <= blockers, row['id']
        assert all(row[field].strip() for field in ['statement', 'acceptance', 'verification', 'owner', 'approval_owner'])
        assert 'shall' in row['statement'] and 'pending' in row['owner_assignment_status']
        assert row['finding_ids'] and set(row['finding_ids']) <= set(data['assessment_sources'])
        assert set(row['closure_evidence_ids']) <= set(data['closure_evidence'])
        for field, key in [('Requirement', 'statement'), ('Acceptance Criteria', 'acceptance'), ('Verification', 'verification'), ('Owner', 'owner'), ('Approval Owner', 'approval_owner'), ('Owner Assignment Status', 'owner_assignment_status')]:
            assert records[row['id']][field] == row[key], (row['id'], field)
        assert all(trace_rows[row['id']][key] == value for key, value in row.items())
    responses = json.loads((ROOT / 'finding_responses.json').read_text(encoding='utf-8'))['responses']
    changes = json.loads((ROOT / 'change_table.json').read_text(encoding='utf-8'))['changes']
    assert {row['id'] for row in responses} == set(data['assessment_sources'])
    assert len(responses) == len(changes) == 6
    for response in responses:
        assert response['position'] == 'Accepted' and response['finding_status'] == 'Open'
        assert response['actual_closure_evidence'] == [] and response['reviewer_acceptance'] is None
        assert set(response['requirements']) <= set(by_id)
        assert any(change['finding_id'] == response['id'] and change['id'] in response['change_ids'] for change in changes)
    for change in changes:
        assert set(change['requirement_ids']) <= set(by_id)
        assert set(change['concept_ids']) <= set(trace['SC_to_SRS'])
    assert all(row['actual_evidence'] == [] and row['approval'] is None for row in data['closure_evidence'].values())
    for source in ROOT.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)', source.read_text(encoding='utf-8')):
            assert (source.parent / target.split('#', 1)[0]).resolve().is_file(), (source.name, target)
    manifest = json.loads((ROOT / 'source_manifest.json').read_text(encoding='utf-8'))
    assert all(renderer.digest(renderer.WORKSPACE / item['path']) == item['sha256'] for item in manifest['inputs'])
    pagination = {}
    for name, ids in [('SC', set(trace['SC_to_SRS'])), ('SRS', set(by_id))]:
        path = ROOT / 'preview' / name / 'pages.json'
        if path.exists():
            pages = json.loads(path.read_text(encoding='utf-8-sig'))
            text = ' '.join(page['Text'] for page in pages)
            assert all(identifier in text for identifier in ids)
            pagination[name] = len(pages)
    if freeze:
        assert set(pagination) == {'SC', 'SRS'}
    report = {'status': 'PASS - document consistency only', 'version': 'v0.2', 'original_requirements_preserved': 41,
              'new_requirements': 3, 'total_requirements': 44, 'concept_elements': 24, 'bidirectional_traceability': True,
              'original_normative_acceptance_verification_unchanged': True, 'no_original_blocker_removed': True,
              'owners_proposed': 44, 'owners_human_confirmed': 0, 'responses_accepted': 6, 'findings_open': 6, 'findings_closed': 0,
              'original_hardware_gaps_open': 13, 'original_parameter_groups_open': 12, 'added_input_contract_open': True,
              'v01_frozen_hashes_verified': count, 'word_content_parity': True, 'word_pages': pagination,
              'safety_tests_executed': False, 'independent_human_review_performed': False,
              'gate': 'CONDITIONAL draft review; BLOCKED safety-credit baseline / implementation release / certification'}
    renderer.save_json(ROOT / 'revision_validation.json', report)
    if freeze:
        outputs = [path for path in ROOT.rglob('*') if path.is_file() and path.suffix in {'.md', '.json', '.docx', '.png', '.emf', '.py'} and path.name != 'freeze_manifest.json']
        frozen = {'version': 'v0.2', 'status': 'Frozen revision draft; all six findings Open; not an approved safety baseline',
                  'files': [{'path': path.relative_to(ROOT).as_posix(), 'sha256': renderer.digest(path)} for path in sorted(outputs)]}
        path = ROOT / 'freeze_manifest.json'
        if path.exists():
            assert json.loads(path.read_text(encoding='utf-8')) == frozen
        else:
            renderer.save_json(path, frozen)
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--freeze', action='store_true')
    args = parser.parse_args()
    check_v01()
    if not args.verify_only:
        assert not (ROOT / 'freeze_manifest.json').exists(), 'Frozen v0.2 must not be regenerated.'
        data = build_registry()
        build_concept()
        concepts = build_trace_and_srs(data)
        build_responses(data)
        build_word_and_manifest(data, concepts)
    verify(args.freeze)


if __name__ == '__main__':
    main()