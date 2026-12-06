from pathlib import Path
import argparse
import importlib.util
import json
import os
import sys
import math
import re
import shutil
import subprocess
import wave
import hashlib
import zipfile
from html.parser import HTMLParser
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[4]
SKILL = WORKSPACE / '.aiMotion/skill/bilingual-demo-video-skills/.github/skills/short-bilingual-demo-video'
FROZEN = WORKSPACE / '.aiMotion/agent/function-safety-agent/work-products/generated-documents'
SLIDES = WORKSPACE / '.aiMotion/methodology/summary_en_work/video-v3'
FFMPEG = next((Path(os.environ['LOCALAPPDATA']) / 'Microsoft/WinGet/Packages').glob('Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe'))
sys.path.insert(0, str(SKILL / 'scripts'))

STORY = [
    ('methodology', '方法论', 'Methodology', 10, 'AI 辅助运动控制固件开发方法论', 'AI-Assisted Motion Firmware Development Methodology',
     '方法论结合横向工作流与纵向工具链。人指导并审阅每个阶段，AI 支持有证据的工程活动与可复用的经验积累。',
    'The methodology combines a workflow and toolchain. People guide each stage; AI supports evidence-aware work and reusable learning.'),
    ('application', '应用示例', 'Application', 12, '功能安全 Agent：从硬件逻辑到概念设计', 'Function safety agent: from hardware logic to concept design',
     '一个主 Agent 负责规划、路由和质量门。四项直接调用的 Skill 支持硬件分析、设计、评审和标准解释；设计角色在修订时复用。',
    'One main agent routes four direct Skills: hardware analysis, design, assessment, and standards. Design is reused for revision.'),
    ('planning', '1 规划', '1 Planning', 8, '1 规划：确认边界和输入基线', '1 Planning: scope and a controlled baseline',
     '先确认输入版本、安全边界、假设和交付物。历史产物不作重放；未满足的证据条件仍是质量门。',
    'Planning fixes scope, inputs, assumptions, and deliverables. Missing evidence remains a quality gate.'),
    ('evidence', '2 证据', '2 Evidence', 14, '2 证据：从真实 Skill 到硬件逻辑', '2 Evidence: from actual Skill instructions to hardware logic',
     '硬件 Skill 先确定性解析网表，再核对 PDF，追踪双通道 STO、诊断回路和共享资源。STM32 承担测试、监测和抑制接口；连接关系不证明安全等级。',
    'The hardware Skill parses netlists before checking PDFs. It traces STO, diagnostics, and shared resources. Connectivity alone proves no safety integrity.'),
    ('design', '3 设计', '3 Design', 24, '3 设计：架构先行，需求可追溯', '3 Design: architecture first, traceable requirements follow',
     '先建立 Safety Concept 架构，再推导 SRS。使用 IC24 STM32C031K4U6，保留业主确认的 SC 2 分配；SIL 3 与 PL e 仍是目标。四十一条需求覆盖二十四个概念要素，并链接来源、验收、验证与阻塞项。双向追溯检查通过，但安全测试尚未执行。',
    'Safety Concept precedes SRS. The STM32 uses the owner-confirmed software capability two allocation. SIL three and PL e remain targets. Forty-one requirements link twenty-four concepts to evidence and verification. Trace checks pass; safety tests remain unexecuted.'),
    ('assessment', '4 评审', '4 Assessment', 12, '4 评审：只读挑战，六项发现仍未关闭', '4 Assessment: read-only challenge, six findings remain open',
     '评审角色只读挑战冻结的 v0.1，提出六项发现。这是同一 AI 的分角色检查，并非组织独立的人类评审；每项发现都要求闭环证据。',
    'The assessor role raises six findings without editing frozen version one. This same-AI role review is not independent human assessment.'),
    ('delivery', '5 修订与交付', '5 Revision & Delivery', 14, '5 修订与交付：保留安全要求与未解决事项', '5 Revision and Delivery: preserve obligations and open issues',
     'v0.2 保留原四十一条需求，新增三条，并链接发现响应与变更表。文档一致性通过，但六项发现仍未关闭；缺失证据继续阻塞放行。所有负责人分配仍待人确认。',
    'Version two preserves forty-one requirements and adds three. All six findings remain open. Missing evidence blocks release. Proposed owners await human confirmation.'),
    ('principle', '人类在环原则', 'HITL principle', 24, 'Human-in-the-Loop / 人类在环', 'Human-in-the-Loop',
     '核心原则是 Human-in-the-Loop：人类始终对决策和结果负责。AI 辅助活动必须让人能够理解、追溯并解释。人指导并审阅每个阶段：规划、证据、设计、评审以及修订与交付。生成草案不等于批准或认证。',
     'Human-in-the-Loop is the design principle. Humans remain accountable for decisions and outcomes. AI-assisted activities remain understandable, traceable, and explainable by humans. People review every stage: planning, evidence, design, assessment, and delivery. Drafts are not approval or certification.')
]


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def setup():
    from check_project import validate
    project = {
        'title': {'zh': '人类在环：功能安全 AI 助手', 'en': 'Human-in-the-Loop: Functional Safety AI'},
        'demo': False, 'max_seconds': 120,
        'languages': {
            'zh': {'voice': 'Chinese captions - no voiceover', 'rate': '+0%', 'caption_only': True},
            'en': {'voice': 'Microsoft Zira Desktop', 'rate': '+0%', 'local_rate': 0}
        },
        'stages': [], 'shots': []
    }
    for index, (stage, zh_label, en_label, budget, zh_title, en_title, zh_text, en_text) in enumerate(STORY, 1):
        project['stages'].append({'id': stage, 'label': {'zh': zh_label, 'en': en_label}})
        project['shots'].append({
            'id': f'{index:02}', 'stage': stage, 'budget_seconds': budget,
            'narration': {'zh': zh_text, 'en': en_text},
            'visual': {
                language: {'type': 'cards', 'title': title, 'subtitle': label,
                           'source': 'Current run / 2026-10-08', 'cards': []}
                for language, title, label in [('zh', zh_title, zh_label), ('en', en_title, en_label)]
            }
        })
    write_json(ROOT / 'project.json', project)
    validate(ROOT)
    print('Storyboard validated:', len(project['shots']), 'shots;', sum(shot['budget_seconds'] for shot in project['shots']), 'seconds budget')
    print('English words:', sum(len(shot['narration']['en'].split()) for shot in project['shots']))


def load_project():
    return json.loads((ROOT / 'project.json').read_text(encoding='utf-8'))


def sentence_chunks(text, language):
    pattern = r'[^。；！？]+[。；！？]?' if language == 'zh' else r'[^.!?]+[.!?]?'
    result = []
    for match in re.finditer(pattern, text):
        value = match.group().strip()
        offset = match.start() + len(match.group()) - len(match.group().lstrip())
        while value:
            limit = 36 if language == 'zh' else 76
            stop = min(limit, len(value))
            if language == 'en' and stop < len(value):
                stop = value.rfind(' ', 0, stop) or stop
            result.append((offset, value[:stop].strip()))
            offset += stop
            value = value[stop:]
            spaces = len(value) - len(value.lstrip())
            offset += spaces
            value = value.lstrip()
    return result


def audio():
    from narrate import stamp
    from build import compile_project, previews
    project = load_project()
    lengths = []
    for shot in project['shots']:
        with wave.open(str(ROOT / 'audio/en' / shot['id'] / 'voice.wav')) as voice:
            lengths.append(voice.getnframes() / voice.getframerate())
    durations = [math.ceil((length + .7) * 30) / 30 for length in lengths]
    remaining = round((118 - sum(durations)) * 30)
    assert remaining >= 0, 'Shorten narration instead of speeding it up.'
    extra = [0] * len(durations)
    priorities = [4, 7, 6, 5, 3, 0, 1, 2]
    for index in range(remaining):
        extra[priorities[index % len(priorities)]] += 1
    durations = [duration + frames / 30 for duration, frames in zip(durations, extra)]
    for shot, length, duration in zip(project['shots'], lengths, durations):
        directory = ROOT / 'audio/en' / shot['id']
        events = json.loads((directory / 'speech-events.json').read_text(encoding='utf-8-sig'))
        assert all(0 <= event['At'] < length for event in events)
        words = [dict(char=event['Char'], at=event['At'],
                      end=events[index + 1]['At'] if index + 1 < len(events) else length,
                      text=event['Text']) for index, event in enumerate(events)]
        write_json(directory / 'words.json', words)
        raw = subprocess.run([str(FFMPEG), '-v', 'error', '-i', str(directory / 'voice.wav'),
                              '-ar', '48000', '-ac', '1', '-f', 's16le', '-'],
                             capture_output=True, check=True).stdout
        frames = round((duration - .7) * 48000)
        assert len(raw) <= frames * 2
        with wave.open(str(directory / 'voice.wav'), 'wb') as voice:
            voice.setnchannels(1); voice.setsampwidth(2); voice.setframerate(48000)
            voice.writeframes(raw + bytes(frames * 2 - len(raw)))
        chunks = sentence_chunks(shot['narration']['en'], 'en')
        captions = []
        for index, (position, text) in enumerate(chunks):
            start = next((word['at'] for word in words if word['char'] >= position), 0)
            next_position = chunks[index + 1][0] if index + 1 < len(chunks) else len(shot['narration']['en'])
            end = next((word['at'] for word in words if word['char'] >= next_position), length)
            captions.append(f'{index + 1}\n{stamp(start)} --> {stamp(max(start + .1, end))}\n{text}\n')
        (directory / 'captions.srt').write_text('\n'.join(captions), encoding='utf-8')
        directory = ROOT / 'audio/zh' / shot['id']
        directory.mkdir(parents=True, exist_ok=True)
        with wave.open(str(directory / 'voice.wav'), 'wb') as voice:
            voice.setnchannels(1); voice.setsampwidth(2); voice.setframerate(48000)
            voice.writeframes(bytes(frames * 2))
        chunks = sentence_chunks(shot['narration']['zh'], 'zh')
        total_characters = sum(len(text) for _, text in chunks)
        offset = .2
        captions = []
        words = []
        for index, (position, text) in enumerate(chunks):
            end = offset + (duration - .9) * len(text) / total_characters
            captions.append(f'{index + 1}\n{stamp(offset)} --> {stamp(end)}\n{text}\n')
            words.append(dict(char=position, at=offset, end=end, text=text))
            offset = end
        (directory / 'captions.srt').write_text('\n'.join(captions), encoding='utf-8')
        write_json(directory / 'words.json', words)
    data = compile_project(ROOT, project, str(FFMPEG))
    previews(ROOT, data)
    print('Compiled seconds:', {language: round(sum(shot['duration'] for shot in shots), 3) for language, shots in data.items()})


def font(size, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc' if bold else 'C:/Windows/Fonts/msyh.ttc', size)


def text(draw, value, position, width, size=32, fill='#19382D', bold=False, gap=10):
    value = ' '.join(value.split())
    lines = []
    line = ''
    for token in re.findall(r'[\u4e00-\u9fff]|\S+\s*', value):
        if draw.textlength(line + token, font=font(size, bold)) > width and line:
            lines.append(line.rstrip()); line = token
        else:
            line += token
    if line:
        lines.append(line.rstrip())
    cursor = position[1]
    for line in lines:
        assert draw.textlength(line, font=font(size, bold)) <= width + 1, line
        draw.text((position[0], cursor), line, font=font(size, bold), fill=fill)
        cursor += size + gap
    return cursor


def base(project, shot, language, source, progress=1):
    image = Image.open(ROOT / 'media/background.png').convert('RGB').resize((1920, 1080))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1920, 210), fill='#174735')
    title = shot['visual'][language]['title']
    text(draw, title, (76, 45), 1770, size=42, fill='white', bold=True)
    stage = [item['id'] for item in project['stages']].index(shot['stage'])
    draw.line((136, 170, 1784, 170), fill='#75A18C', width=3)
    for index, item in enumerate(project['stages']):
        center = 136 + index * 1648 / 7
        color = '#EFC45A' if index == stage else '#BED0C6'
        draw.ellipse((center - 6, 164, center + 6, 176), fill=color)
        label = item['label'][language]
        draw.text((center - draw.textlength(label, font=font(18)) / 2, 128), label, font=font(18), fill=color)
    previous = max(0, stage - 1)
    marker = 136 + (previous + (stage - previous) * progress) * 1648 / 7
    draw.ellipse((marker - 12, 158, marker + 12, 182), fill='#EFC45A')
    draw.rectangle((60, 230, 1860, 938), fill='#F0F5F2')
    draw.rectangle((0, 938, 1920, 983), fill='#174735')
    text(draw, source, (76, 945), 1770, size=22, fill='#F0F5F2')
    draw.rectangle((0, 983, 1920, 1080), fill='#102F24')
    return image


def paste_fit(image, source, box):
    asset = Image.open(source).convert('RGB') if isinstance(source, Path) else source.convert('RGB')
    left, top, right, bottom = box
    fitted = ImageOps.contain(asset, (right - left, bottom - top), Image.Resampling.LANCZOS)
    image.paste(fitted, (left + (right - left - fitted.width) // 2, top + (bottom - top - fitted.height) // 2))


def panel(project, shot, language, kind, progress=1):
    source = {
        'slide1': 'Methodology slide 01 / native PowerPoint render',
        'slide2': 'Application slide 02 / native PowerPoint body crop / Direct Skills, not concurrent agents',
        'plan': 'demo-planning.md / current run / editorial summary',
        'skill': 'safety-sch-analyzer / SKILL.md / actual excerpt, reformatted',
        'hardware': 'v0.1 / architecture.png / derived concept illustration; not a validation result',
        'concept': 'Safety Concept v0.1 / native Word page 3 crop / provisional design',
        'requirement': 'v0.1 / requirements.json / exact source text, reformatted',
        'assessment': 'v0.2 / assessor_findings_v0.1.md + finding_responses.json / original findings retained',
        'revision': 'v0.2 / finding_responses.json + change_table.json / exact identifiers and statuses',
        'human': 'Owner-provided Human-in-the-Loop principle / concept illustration / approvals pending'
    }[kind]
    image = base(project, shot, language, source, progress)
    draw = ImageDraw.Draw(image)
    if kind.startswith('slide'):
        asset = SLIDES / f'slide-{kind[-1]}.png'
        if kind == 'slide2':
            asset = Image.open(asset).crop((45, 265, 1880, 992))
        paste_fit(image, asset, (75, 235, 1845, 910))
    elif kind == 'hardware':
        paste_fit(image, FROZEN / 'v0.1/architecture.png', (85, 255, 1835, 855))
        text(draw, 'IC24 STM32C031K4U6 / test + observe + inhibit / shared resources are not independent channels', (115, 868), 1690, size=28, bold=True)
    elif kind == 'concept':
        page = Image.open(FROZEN / 'v0.1/preview/SC/page_003.png')
        paste_fit(image, page.crop((205, 165, 1290, 685)), (90, 245, 1830, 915))
    elif kind == 'skill':
        content = (WORKSPACE / '.aiMotion/agent/function-safety-agent/skills/safety-sch-analyzer/SKILL.md').read_text(encoding='utf-8')
        excerpt = content.split('## Purpose\n', 1)[1].split('\n## Use This Skill When', 1)[0].strip()
        text(draw, 'safety-sch-analyzer / SKILL.md', (110, 275), 1690, size=40, bold=True)
        cursor = text(draw, excerpt, (110, 355), 1690, size=31, gap=15)
        assert cursor < 875
        draw.line((110, 866, 1810, 866), fill='#3274B8', width=5)
        text(draw, 'PST netlists → deterministic graph → PDF verification → evidence + open gaps', (110, 887), 1690, size=27, bold=True)
    elif kind == 'requirement':
        requirement = json.loads((FROZEN / 'v0.1/requirements.json').read_text(encoding='utf-8'))['requirements'][0]
        text(draw, requirement['id'] + ' / ' + requirement['name'], (110, 260), 1690, size=38, bold=True)
        cursor = 335
        for label, value in [('CONCEPT / SOURCE', ', '.join(requirement['concepts']) + ' / ' + ', '.join(requirement['sources'])),
                             ('REQUIREMENT', requirement['statement']), ('ACCEPTANCE', requirement['acceptance']),
                             ('VERIFICATION', requirement['verification']), ('BLOCKERS', ', '.join(requirement['blockers']))]:
            draw.text((110, cursor), label, font=font(25, True), fill='#138C91')
            cursor = text(draw, value, (395, cursor), 1415, size=27, gap=8) + 20
        assert cursor <= 938, cursor
    elif kind == 'assessment':
        responses = json.loads((FROZEN / 'v0.2/finding_responses.json').read_text(encoding='utf-8'))['responses']
        text(draw, 'Frozen v0.1 / read-only assessor-role pass', (110, 266), 1690, size=38, bold=True)
        for index, response in enumerate(responses):
            cursor = 355 + index * 75
            draw.text((110, cursor), response['id'], font=font(28, True), fill='#AF4F79')
            text(draw, response['title'], (400, cursor), 1040, size=28)
            draw.text((1510, cursor), response['severity'] + ' / Open', font=font(27, True), fill='#9B373D')
        text(draw, 'Same-AI role review; not organizationally independent human assessment.', (110, 863), 1690, size=28, bold=True)
    elif kind == 'revision':
        responses = json.loads((FROZEN / 'v0.2/finding_responses.json').read_text(encoding='utf-8'))['responses']
        response = responses[0]
        text(draw, '41 retained + 3 added = 44 requirements', (110, 270), 1690, size=44, bold=True)
        fields = [('FINDING', response['id'] + ' / ' + response['title']),
                  ('CHANGE', ', '.join(response['change_ids']) + ' → STO-SRS_FW-S-017'),
                  ('RESPONSE', response['action']), ('POSITION / STATUS', response['position'] + ' / ' + response['finding_status']),
                  ('CLOSURE EVIDENCE', str(response['actual_closure_evidence']) + ' / reviewer_acceptance = null')]
        cursor = 375
        for label, value in fields:
            draw.text((110, cursor), label, font=font(26, True), fill='#BC6B20')
            cursor = text(draw, value, (515, cursor), 1270, size=30, gap=10) + 25
        text(draw, '6 Open / 0 closed / proposed ownership unapproved / safety release blocked', (110, 865), 1690, size=29, bold=True)
    elif kind == 'human':
        responsibility = '人类始终对决策和结果负责' if language == 'zh' else 'Humans remain accountable for decisions and outcomes.'
        text(draw, responsibility, (110, 275), 1690, size=43, bold=True)
        values = [('能够理解', 'Understandable', '知道输入、行动与限制', 'Know the inputs, actions, and limits.'),
                  ('能够追溯', 'Traceable', '来源 → 决策 → 需求 → 变更', 'Sources → decisions → requirements → changes'),
                  ('能够解释', 'Explainable', '说清理由、证据与未解决事项', 'Explain rationale, evidence, and unresolved issues.')]
        for index, (zh_title, en_title, zh_body, en_body) in enumerate(values):
            left = 110 + index * 568
            draw.line((left, 434, left + 510, 434), fill=['#3274B8', '#138C91', '#BC6B20'][index], width=8)
            text(draw, zh_title if language == 'zh' else en_title, (left, 470), 510, size=39, bold=True)
            text(draw, zh_body if language == 'zh' else en_body, (left, 540), 505, size=30, gap=14)
        gate = '人审阅 → 人决定是否接受 → 人承担结果' if language == 'zh' else 'Human review → human acceptance decision → human accountability'
        text(draw, gate, (110, 730), 1690, size=34, bold=True)
        stages = '规划 → 证据 → 设计 → 评审 → 修订与交付' if language == 'zh' else 'Planning → Evidence → Design → Assessment → Revision and Delivery'
        text(draw, stages, (110, 790), 1690, size=27, bold=True)
        status = '本次：6 项发现未关闭；0 项正式批准。草案不等于批准或认证。' if language == 'zh' else 'This run: 6 findings open; 0 formal approvals. Drafts are not approval or certification.'
        text(draw, status, (110, 840), 1690, size=30, fill='#8A343D', bold=True)
    else:
        paragraphs = [('BASELINE', 'Current board inputs + MCU identity + owner requirements + template structure'),
                      ('BOUNDARY', 'Hardware STO demand response + proposed MCU diagnostics / inhibit authority'),
                      ('GATES', 'Freeze v0.1 → read-only challenge → v0.2 responses → human evidence decisions')]
        for index, (label, value) in enumerate(paragraphs):
            cursor = 300 + index * 185
            text(draw, label, (110, cursor), 1600, size=30, fill='#3274B8', bold=True)
            text(draw, value, (110, cursor + 55), 1650, size=36)
    draw.rectangle((60, 914, 1860, 938), fill='#DAE9DF')
    human_band = '人指导并审阅所有阶段；是否接受与批准由人决定。' if language == 'zh' else 'Human guidance and review throughout every stage; acceptance and approval remain human decisions.'
    text(draw, human_band, (90, 914), 1740, size=17, bold=True)
    return image


def encode_frames(frames, target):
    command = [str(FFMPEG), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080',
               '-r', '30', '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-threads', '2',
               '-pix_fmt', 'yuv420p', '-video_track_timescale', '15360', str(target)]
    subprocess.run(command, input=b''.join(frame.tobytes() for frame in frames), capture_output=True, check=True)


def speech_time(shot, anchor):
    words = json.loads((ROOT / 'audio/en' / shot['id'] / 'words.json').read_text(encoding='utf-8'))
    position = shot['narration']['en'].index(anchor)
    return next(word['at'] for index, word in enumerate(words)
                if word['char'] <= position < (words[index + 1]['char'] if index + 1 < len(words) else len(shot['narration']['en'])))


def visuals():
    from check_project import validate
    from build import compile_project, previews
    project = load_project()
    compiled = json.loads((ROOT / 'build/compiled.json').read_text(encoding='utf-8'))
    recordings = {
        '03': ('2026-10-08 15-00-27.mp4', 88, '1 Planning'),
        '04': ('2026-10-08 15-04-17.mp4', 440, '2 Evidence'),
        '05': ('2026-10-08 15-20-56.mp4', 1260, '3 Design'),
        '06': ('2026-10-08 16-45-59.mp4', 365, '4 Assessment'),
        '07': ('2026-10-08 16-55-13.mp4', 1270, '5 Revision and Delivery')
    }
    schedule = {
        '01': [(0, 'slide1')], '02': [(0, 'slide2')], '03': [(0, 'plan')],
        '04': [(0, 'skill'), (speech_time(project['shots'][3], 'It traces'), 'hardware')],
        '05': [(0, 'concept'), (speech_time(project['shots'][4], 'Forty-one'), 'requirement')],
        '06': [(0, 'assessment')], '07': [(0, 'revision')], '08': [(0, 'human')]
    }
    ledger = []
    for language, shots in compiled.items():
        for compiled_shot, shot in zip(shots, project['shots']):
            directory = ROOT / 'build' / language / shot['id']
            directory.mkdir(parents=True, exist_ok=True)
            items = schedule[shot['id']]
            cues = []
            assets = []
            for index, (at, kind) in enumerate(items):
                filename = f'media/{language}-{shot["id"]}-{kind}.png'
                image = panel(project, shot, language, kind)
                image.save(ROOT / filename)
                assets.append(image)
                cues.append({'at': at, 'image': filename, 'imageSize': [1920, 1080], 'crop': [0, 0, 1920, 1080],
                             'box': [70, 230, 1780, 700], 'title': shot['visual'][language]['title'],
                             'body': 'Real evidence / current run' if kind != 'human' else 'Concept illustration',
                             'source': kind + ' / current run'})
            shot['visual'][language].update(type='evidence', cues=cues)
            assets[0].save(directory / 'poster.png')
            transition = directory / 'transition.mp4'
            encode_frames([panel(project, shot, language, items[0][1], frame / 17) for frame in range(18)], transition)
            parts = [{'kind': 'video', 'file': str(transition), 'duration': .6}]
            clip_end = .6
            if shot['id'] in recordings:
                filename, start, label = recordings[shot['id']]
                raw = WORKSPACE / '_obs_drill/videos' / filename
                snippet = directory / 'recording.mp4'
                background = directory / 'recording-base.png'
                backdrop = base(project, shot, language, label + ' / actual recording / normal speed / chat-pane crop')
                backdrop_draw = ImageDraw.Draw(backdrop)
                text(backdrop_draw, label.upper(), (825, 305), 910, size=34, fill='#138C91', bold=True)
                text(backdrop_draw, shot['visual'][language]['title'], (825, 390), 910, size=43, bold=True)
                captions = {
                    '03': 'Input baseline / scope / assumptions / quality gates',
                    '04': 'PST parsing → PDF checks → source-backed paths / gaps remain open',
                    '05': '24 concepts / 41 requirements / provisional design drafts',
                    '06': 'Read-only role review / 6 findings / no human approval',
                    '07': '41 retained + 3 added / 6 Open / 0 closed'
                }
                text(backdrop_draw, captions[shot['id']], (825, 585), 910, size=34, gap=16)
                text(backdrop_draw, 'Actual recording / 1.0× speed / editorial annotation', (825, 850), 925, size=25)
                backdrop.save(background)
                filter_complex = '[0:v]crop=790:870:1120:45,scale=630:694[clip];[1:v][clip]overlay=105:236:shortest=1[out]'
                subprocess.run([str(FFMPEG), '-y', '-v', 'error', '-ss', str(start), '-i', str(raw), '-loop', '1', '-i', str(background),
                                '-filter_complex_threads', '1', '-filter_complex', filter_complex, '-map', '[out]', '-t', '2.4',
                                '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-threads', '2', '-r', '30',
                                '-pix_fmt', 'yuv420p', '-video_track_timescale', '15360', str(snippet)], capture_output=True, check=True)
                parts.append({'kind': 'video', 'file': str(snippet), 'duration': 2.4})
                clip_end = 3
                ledger.append({'shot': shot['id'], 'language': language, 'recording': str(raw.relative_to(WORKSPACE)), 'in': start, 'out': start + 2.4, 'speed': 1})
            for index, (at, kind) in enumerate(items):
                stop = items[index + 1][0] if index + 1 < len(items) else compiled_shot['duration']
                start = max(at, clip_end)
                if stop > start:
                    parts.append({'kind': 'image', 'file': str(ROOT / cues[index]['image']), 'duration': stop - start})
            assert abs(sum(part['duration'] for part in parts) - compiled_shot['duration']) < .001
            write_json(directory / 'parts.json', parts)
    write_json(ROOT / 'project.json', project)
    write_json(ROOT / 'source-clips.json', ledger)
    validate(ROOT)
    data = compile_project(ROOT, project, str(FFMPEG))
    previews(ROOT, data)
    print('Visuals validated:', sum(len(shots) for shots in data.values()), 'bilingual shots')


def check_frozen():
    result = {}
    for version in ['v0.1', 'v0.2']:
        manifest = json.loads((FROZEN / version / 'freeze_manifest.json').read_text(encoding='utf-8'))
        for entry in manifest['files']:
            assert hashlib.sha256((FROZEN / version / entry['path']).read_bytes()).hexdigest() == entry['sha256'], entry['path']
        result[version] = len(manifest['files'])
    registry = json.loads((FROZEN / 'v0.2/requirements.json').read_text(encoding='utf-8'))
    responses = json.loads((FROZEN / 'v0.2/finding_responses.json').read_text(encoding='utf-8'))['responses']
    assert len(registry['requirements']) == 44
    assert len(responses) == 6 and all(response['finding_status'] == 'Open' and not response['actual_closure_evidence'] for response in responses)
    return result


def finish():
    from build import compose, finish as skill_finish
    project = load_project()
    data = json.loads((ROOT / 'build/compiled.json').read_text(encoding='utf-8'))
    evidence = check_frozen()
    for language, shots in data.items():
        for shot in shots:
            compose(ROOT, language, shot, str(FFMPEG))
            print('Encoded', language, shot['id'], flush=True)
    output = skill_finish(ROOT, project, data, str(FFMPEG))
    for name in ['principles.html', 'source-clips.json']:
        shutil.copy2(ROOT / name, output / name)
    material_root = output / 'materials'
    material_manifest = []
    for version in ['v0.1', 'v0.2']:
        names = [f'LXM18H_STO_SC_FW_{version}.docx', f'LXM18H_STO_SRS_FW_{version}.docx', 'requirements.json', 'traceability.json']
        if version == 'v0.2':
            names += ['finding_responses.json', 'change_table.json', 'closure_evidence.json', 'assessor_findings_v0.1.md']
        for name in names:
            destination = material_root / version / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(FROZEN / version / name, destination)
            material_manifest.append({'file': str(destination.relative_to(output)).replace('\\', '/'),
                                      'source': str((FROZEN / version / name).relative_to(WORKSPACE)).replace('\\', '/'),
                                      'sha256': hashlib.sha256(destination.read_bytes()).hexdigest()})
    write_json(output / 'materials/manifest.json', material_manifest)
    viewer = (output / 'index.html').read_text(encoding='utf-8')
    viewer = viewer.replace('<title>Skill demonstration</title>', '<title>Human-in-the-Loop functional safety</title>')
    viewer = viewer.replace("'PingFang SC',Arial", "'Microsoft YaHei','Segoe UI',sans-serif")
    viewer = viewer.replace('border-radius:23px', 'border-radius:8px').replace('border-radius:22px', 'border-radius:8px')
    viewer = viewer.replace('border-radius:20px', 'border-radius:6px').replace('border-radius:15px', 'border-radius:6px')
    viewer = viewer.replace("l==='zh'?'中文':l==='en'?'English':l", "l==='zh'?'中文 · 字幕版':l==='en'?'English · Narrated':l")
    viewer = viewer.replace('+`<span>${zh?\'配音与字幕 · 切换保留讲解位置\':\'Narration and subtitles · Switching retains the current explanation\'}</span>`', '')
    viewer = viewer.replace('<div class="links" id="animations">', '<div class="links"><a href="principles.html">Human-in-the-Loop / 人类在环</a><a href="materials/manifest.json">Evidence materials / 证据材料</a><a id="mp4" download>MP4</a></div><div class="links" id="animations">')
    viewer = viewer.replace("const zh=lang==='zh';", "const zh=lang==='zh';el('mp4').href='video-'+lang+'.mp4';")
    (output / 'index.html').write_text(viewer, encoding='utf-8')
    write_json(output / 'validation.json', {'frozen_hashes_unchanged': evidence, 'requirements': 44, 'findings_open': 6,
                                          'findings_closed': 0, 'human_approvals': 0, 'Chinese_audio': 'Caption-only, silent timing carrier',
                                          'English_audio': 'Offline Microsoft Zira narration, native word timings',
                                          'full_decode': 'Passed for both MP4s', 'browser_tests': 'Pending'})
    print('Encoding complete; browser verification pending.', flush=True)


def archive():
    output = ROOT / 'deliverable'
    destination_root = WORKSPACE / 'deliverables/Short'
    theme = 'Human-in-the-Loop功能安全协作-简约版-v3'
    destination = destination_root / theme
    package = destination_root / (theme + '.zip')
    assert not destination.exists() and not package.exists(), 'Preserve existing deliveries.'
    shutil.copytree(output, destination)
    filenames = {'zh': theme + '-中文.mp4', 'en': theme + '-English.mp4'}
    for language, filename in filenames.items():
        (destination / f'video-{language}.mp4').rename(destination / filename)
    viewer_path = destination / 'index.html'
    viewer = viewer_path.read_text(encoding='utf-8')
    viewer = viewer.replace('const project=', 'const videoFiles=' + json.dumps(filenames, ensure_ascii=False) + ';const project=', 1)
    viewer = viewer.replace("v.src='video-'+lang+'.mp4'", 'v.src=videoFiles[lang]')
    viewer = viewer.replace("el('mp4').href='video-'+lang+'.mp4'", "el('mp4').href=videoFiles[lang]")
    for removed in ['English narration · 6 findings remain open', '中文字幕版 · 无中文配音']:
        assert removed not in viewer
    viewer_path.write_text(viewer, encoding='utf-8')
    shutil.copy2(SLIDES / 'Motion_FW_AI_Methodology.video-v3.pptx', destination / 'materials/Methodology-and-Application-v3.pptx')
    references = []
    class References(HTMLParser):
        def handle_starttag(self, tag, attributes):
            references.extend(value for key, value in attributes if key in ['src', 'href'] and value)
    for html_path in destination.glob('*.html'):
        references.clear()
        References().feed(html_path.read_text(encoding='utf-8'))
        for reference in references:
            if not reference.startswith(('#', 'http:', 'https:', 'data:')):
                assert (html_path.parent / reference.split('#')[0]).exists(), reference
    hashes = {path.relative_to(destination).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in sorted(destination.rglob('*')) if path.is_file() and path.name != 'SHA256.json'}
    write_json(destination / 'SHA256.json', hashes)
    with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
        for path in sorted(destination.rglob('*')):
            if path.is_file():
                zipped.write(path, arcname=theme + '/' + path.relative_to(destination).as_posix())
    with zipfile.ZipFile(package) as zipped:
        assert zipped.testzip() is None
        for name, digest in hashes.items():
            assert hashlib.sha256(zipped.read(theme + '/' + name)).hexdigest() == digest
    write_json(ROOT / 'delivery.json', {'directory': destination.relative_to(WORKSPACE).as_posix(),
                                      'package': package.relative_to(WORKSPACE).as_posix(), 'videos': filenames,
                                      'sha256_files': len(hashes), 'zip_integrity': 'Passed', 'offline_references': 'Passed'})
    print('Themed delivery, offline references, hashes and ZIP integrity passed.')


def application():
    from build import compose, finish as skill_finish
    previous = ROOT.parent / 'hitl-short-v2'
    project = load_project()
    data = json.loads((ROOT / 'build/compiled.json').read_text(encoding='utf-8'))
    viewer = (ROOT / 'deliverable/index.html').read_text(encoding='utf-8')
    for language, shots in data.items():
        for compiled_shot in shots:
            compiled_shot['voice'] = compiled_shot['voice'].replace(str(previous), str(ROOT))
            directory = ROOT / 'build' / language / compiled_shot['id']
            parts = json.loads((directory / 'parts.json').read_text(encoding='utf-8'))
            for part in parts:
                part['file'] = part['file'].replace(str(previous), str(ROOT))
            write_json(directory / 'parts.json', parts)
        shot = project['shots'][1]
        assert shot['stage'] == 'application'
        image = panel(project, shot, language, 'slide2')
        image.save(ROOT / f'media/{language}-02-slide2.png')
        directory = ROOT / 'build' / language / '02'
        image.save(directory / 'poster.png')
        encode_frames([panel(project, shot, language, 'slide2', frame / 17) for frame in range(18)], directory / 'transition.mp4')
        compose(ROOT, language, shots[1], str(FFMPEG))
        for compiled_shot in shots:
            if compiled_shot['id'] != '02':
                filename = Path('build') / language / compiled_shot['id'] / 'segment.mp4'
                assert hashlib.sha256((ROOT / filename).read_bytes()).digest() == hashlib.sha256((previous / filename).read_bytes()).digest()
    write_json(ROOT / 'build/compiled.json', data)
    output = skill_finish(ROOT, project, data, str(FFMPEG))
    (output / 'index.html').write_text(viewer, encoding='utf-8')
    validation = json.loads((output / 'validation.json').read_text(encoding='utf-8'))
    validation.update(revision='v3: restore original sequential application logic and feedback loop',
                      changed_video_shots=['02'], other_segments='Byte-identical to v2',
                      full_decode='Passed for both v3 MP4s', frozen_hashes_unchanged=check_frozen())
    write_json(output / 'validation.json', validation)
    print('Only Application segments changed; both complete videos decoded successfully.')


def serve():
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    class MediaHandler(SimpleHTTPRequestHandler):
        def send_head(self):
            path = Path(self.translate_path(self.path))
            if not path.is_file():
                return super().send_head()
            size = path.stat().st_size
            start, end = 0, size - 1
            request_range = self.headers.get('Range')
            if request_range:
                match = re.fullmatch(r'bytes=(\d+)-(\d*)', request_range)
                if not match:
                    self.send_error(416)
                    return None
                start = int(match[1])
                end = min(int(match[2]) if match[2] else end, end)
                if start > end:
                    self.send_error(416)
                    return None
            self.send_response(206 if request_range else 200)
            self.send_header('Content-Type', self.guess_type(str(path)))
            self.send_header('Content-Length', str(end - start + 1))
            self.send_header('Accept-Ranges', 'bytes')
            if request_range:
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            self.end_headers()
            with path.open('rb') as media:
                media.seek(start)
                return BytesIO(media.read(end - start + 1))
    def handler(*arguments, **keywords):
        return MediaHandler(*arguments, directory=str(ROOT / 'deliverable'), **keywords)
    with ThreadingHTTPServer(('127.0.0.1', 8768), handler) as server:
        print('Temporary range-aware media validation: http://127.0.0.1:8768/', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['setup', 'audio', 'visuals', 'finish', 'archive', 'serve', 'application'])
    parser.add_argument('--directory', type=Path, default=ROOT.parent / 'hitl-short-v3')
    arguments = parser.parse_args()
    ROOT = arguments.directory.resolve()
    if not ROOT.exists():
        source = ROOT.parent / 'hitl-short-v2' if arguments.phase == 'application' else Path(__file__).resolve().parent
        ignored = ['qc', '__pycache__'] if arguments.phase == 'application' else ['audio', 'build', 'deliverable', 'qc', '__pycache__']
        shutil.copytree(source, ROOT, ignore=shutil.ignore_patterns(*ignored))
    {'setup': setup, 'audio': audio, 'visuals': visuals, 'finish': finish, 'archive': archive, 'serve': serve, 'application': application}[arguments.phase]()