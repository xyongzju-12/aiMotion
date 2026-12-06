"""Behavioral regression checks for the template mapping and card generator."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pptx import Presentation
from generate_techpan import TechpanGenerator, parse_markdown_card_content, parse_diagram

SKILL = Path(__file__).resolve().parent.parent
AGENT = SKILL.parent.parent
AIMOTION = AGENT.parent.parent
TEMPLATE = AGENT / 'work/Tecno Card Motion_partX.pptx'
CONTENT = SKILL / 'references/card1-fpga-platform-content.md'


class TechpanBehavior(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='techpan-test-')
        self.work = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def cli(self, script, *args):
        return subprocess.run([sys.executable, str(script), *map(str,args)],
            capture_output=True, text=True, encoding='utf-8', timeout=30,
            env=dict(os.environ,PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1'))

    def test_single_card_has_only_requested_slide_and_complete_native_diagram(self):
        before = hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()
        gen = TechpanGenerator(TEMPLATE,self.work/'one.pptx')
        card = parse_markdown_card_content(CONTENT)[0]
        gen.generate_slide(card)
        gen.save()
        prs = Presentation(self.work/'one.pptx')
        self.assertEqual(len(prs.slides),1)
        names = [s.name for s in prs.slides[0].shapes]
        self.assertEqual(sum(n.startswith('region:') for n in names),4)
        self.assertEqual(sum(n.startswith('node:') for n in names),len(card['diagram']['native']['nodes']))
        self.assertIn('node:pi',names)
        self.assertIn('31.25',prs.slides[0].notes_slide.notes_text_frame.text)
        self.assertEqual(hashlib.sha256(TEMPLATE.read_bytes()).hexdigest(),before)

    def test_multiple_cards_and_unrestricted_id(self):
        original = CONTENT.read_text(encoding='utf-8')
        test_input = self.work/'two.md'
        test_input.write_text(original+'\n'+original.replace('## Card 1:', '## Card 9:'),encoding='utf-8')
        cards = parse_markdown_card_content(test_input)
        self.assertEqual([c['card_index'] for c in cards],[1,9])
        r = self.cli(SKILL/'scripts/generate_techpan.py','--template',TEMPLATE,
                     '--content',test_input,'--card',9,'--output',self.work/'nine.pptx')
        self.assertEqual(r.returncode,0,r.stderr)
        p = Presentation(self.work/'nine.pptx')
        self.assertEqual(len(p.slides),1)
        self.assertTrue(any(s.has_text_frame and s.text.startswith('Card 9:') for s in p.slides[0].shapes))
        gen=TechpanGenerator(TEMPLATE,self.work/'both.pptx')
        for card in cards:
            gen.generate_slide(card)
        gen.save()
        self.assertEqual(len(Presentation(self.work/'both.pptx').slides),2)

    def test_card2_distinguishes_regenerating_branches_from_supply_and_sync(self):
        card = parse_markdown_card_content(SKILL/'references/card2-multi-axis-platform-content.md')[0]
        gen = TechpanGenerator(TEMPLATE, self.work/'card2.pptx')
        gen.generate_slide(card)
        gen.save()
        prs = Presentation(self.work/'card2.pptx')
        self.assertEqual(len(prs.slides), 1)
        shapes = {s.name: s for s in prs.slides[0].shapes}
        for axis in ('inv_a', 'inv_b'):
            edge = shapes[f'edge:bus:{axis}:0']
            self.assertEqual(edge._element.xpath('.//a:headEnd')[0].get('type'), 'triangle')
            self.assertEqual(edge._element.xpath('.//a:tailEnd')[0].get('type'), 'triangle')
            self.assertEqual(str(edge.line.color.rgb), 'B66A12')
        supply = shapes['edge:supply:bus:0']
        self.assertEqual(supply._element.xpath('.//a:headEnd'), [])
        self.assertEqual(supply._element.xpath('.//a:tailEnd')[0].get('type'), 'triangle')
        for axis in ('module_a', 'module_b'):
            edge = shapes[f'edge:ctrl:{axis}:0']
            self.assertEqual(str(edge.line.color.rgb), '0078D4')
            self.assertEqual(edge._element.xpath('.//a:prstDash')[0].get('val'), 'dash')
            self.assertLessEqual(abs(edge.begin_x-edge.end_x), 1)
        self.assertIn('phase outputs are not tied together', prs.slides[0].notes_slide.notes_text_frame.text)

    def test_invalid_power_and_sync_edge_settings_fail(self):
        card = parse_markdown_card_content(SKILL/'references/card2-multi-axis-platform-content.md')[0]
        for field, value in [('from_offset', 1.1), ('to_offset', float('nan')),
                             ('kind', 'unknown'), ('bidirectional', 'true')]:
            data = json.loads(json.dumps(card['diagram']['native']))
            data['edges'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                parse_diagram('```techpan-diagram\n'+json.dumps(data)+'\n```', self.work)

    def test_missing_card_and_source_overwrite_fail(self):
        script=SKILL/'scripts/generate_techpan.py'
        before=hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()
        for tail in [('--card','42','--output',self.work/'missing.pptx'),('--output',TEMPLATE)]:
            result=self.cli(script,'--template',TEMPLATE,'--content',CONTENT,*tail)
            self.assertEqual(result.returncode,2,result.stderr)
        self.assertFalse((self.work/'missing.pptx').exists())
        self.assertEqual(hashlib.sha256(TEMPLATE.read_bytes()).hexdigest(),before)

    def test_broken_diagram_and_duplicate_id_fail(self):
        text=CONTENT.read_text(encoding='utf-8')
        broken=self.work/'broken.md'
        changed = re.sub(r'"from"\s*:\s*"adc"', '"from":"missing"', text, count=1)
        self.assertNotEqual(changed, text, 'Test fixture must mutate a real endpoint')
        broken.write_text(changed,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'endpoint'):
            parse_markdown_card_content(broken)
        broken.write_text(text+'\n'+text,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'duplicate card ID'):
            parse_markdown_card_content(broken)

    def test_legacy_content_is_not_silently_reinterpreted(self):
        with self.assertRaisesRegex(ValueError,'Migrate legacy'):
            parse_markdown_card_content(SKILL/'references/techpan-cards2-5-legacy.md')

    def test_shared_entrypoint_uses_canonical_generator(self):
        result=self.cli(AIMOTION/'skill/techpan/scripts/generate_techpan.py',
                        '--template',TEMPLATE,'--content',CONTENT,'--output',self.work/'shared.pptx')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(len(Presentation(self.work/'shared.pptx').slides),1)

    def test_extraction_preserves_source_slots_including_empty_content(self):
        output=self.work/'extracted.md'
        result=self.cli(SKILL/'scripts/extract_techpan.py','--template',TEMPLATE,'--output',output)
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads(output.with_suffix('.layout.json').read_text(encoding='utf-8'))
        prs=Presentation(TEMPLATE)
        self.assertEqual(len(data['slides']),len(prs.slides))
        for row,slide in zip(data['slides'],prs.slides):
            by_id={s.shape_id:s for s in slide.shapes}
            for region in row['regions'].values():
                self.assertEqual(region['text'],by_id[region['shape_id']].text.replace('\v','\n').strip())
        self.assertIn('For customer benefits',data['slides'][0]['regions']['Potential positive impacts on the offer']['text'])


if __name__=='__main__':
    unittest.main(verbosity=2)
