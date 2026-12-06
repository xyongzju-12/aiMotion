# Human-in-the-Loop: Functional Safety AI

## Editions

Both editions are approximately 118 seconds, 1920 x 1080, 30 fps, with burned-in localized subtitles. English has offline Microsoft Zira narration at normal rate. Chinese is a clearly labelled **caption-only edition without Chinese voiceover**: the cloud TTS returned no audio and the installed desktop voices support English only. Its silent WAV is a compositor timing carrier, not spoken narration.

English captions use real native-rate SAPI speech events. SAPI's 48 kHz output produced incorrect word positions; 16 kHz output was checked against all eight waveforms before resampling to 48 kHz. Chinese captions use character-weighted reading time within the corresponding shots. Evidence changes use English word positions, mirrored into the Chinese caption-only timeline; they are not Chinese speech alignment.

## Sources And Illustration

- Context and architecture: native rendered images from the English methodology PowerPoint, not recordings.
- Execution: the fresh 03 Planning, 04 Hardware, 05 Generation, 06 Assessment and 07 Revision OBS captures. Each excerpt plays at 1.0x speed. Chat-pane crops and separate editorial annotations improve readability; no artificial success UI is generated. Exact source filenames and in/out points are in source-clips.json. Raw recordings are not included in the share package.
- Hardware Skill: exact Purpose paragraphs from safety-sch-analyzer/SKILL.md, reformatted as an excerpt. The workflow label is editorial explanation. Hardware illustration: the freshly generated v0.1 architecture image, explicitly a proposed concept rather than a validation result.
- Generation: native Word rendering of Safety Concept v0.1 page 3, cropped around its diagram; exact first requirement fields from v0.1/requirements.json, reformatted for reading. Acceptance criteria are required future results, not test observations.
- Assessment/revision: finding titles, identifiers, severities, responses, status and closure fields from the frozen v0.2 finding snapshot and finding_responses.json. The original assessment occurred in chat and was later preserved in the v0.2 snapshot.
- Closing principle: owner-provided Human-in-the-Loop wording and a bilingual concept illustration. Moving stage indicators are teaching animation, not agent execution status. The corresponding offline HTML concept page is principles.html.

## Engineering Status

Safety Concept means SC in the document title. Software systematic capability SC 2 is an owner-provided, external-assessor-confirmed allocation whose underlying decision record was not inspected in this run. SIL 3 and PL e remain targets, not achieved certification.

v0.1 has 41 requirements and 24 concept elements. v0.2 retains every original normative statement, acceptance criterion and verification method and adds three requirements, for 44. Six findings remain Open; no finding is closed. Ownership is proposed, not human-approved. Thirteen hardware gaps, the original twelve parameter groups and the added STO input contract remain unapproved. No implementation or safety tests, formal human approval, certification or organizationally independent human assessment was performed. The assessor-role challenge used the same AI.

Humans remain accountable for decisions and outcomes. AI-assisted activities remain understandable, traceable and explainable by humans. A generated correction is not closure evidence; review and acceptance remain human gates. No measured efficiency or delivery-date claim is made.

## Share Boundary

The curated materials contain only the current generated Word drafts, requirement/trace registries, finding/change/closure records and finding snapshot. They are engineering drafts for the authorized review audience, not public-release evidence.

The restricted STM32 source PDF, its page images, raw workspace logs and raw recordings are excluded. Device facts are paraphrased in generated work products; restricted source pages are not redistributed. Preserve the full offline directory for local playback. The package includes localized MP4s, SRT, scripts, posters, source notes, concept assets, selected evidence, a file hash manifest and ZIP.