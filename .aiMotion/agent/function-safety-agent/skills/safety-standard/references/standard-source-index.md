# Standard Source Index

Use this file to understand what local source material is available before giving source-backed standard interpretation.

## Local Standard Folder

The function-safety agent repository contains `.aiMotion/agent/function-safety-agent/reference/standard/` with IEC 61508 and ISO 13849-related materials.

### ISO 13849 source material

| File | Use |
|---|---|
| `.aiMotion/agent/function-safety-agent/reference/standard/ISO13849-1_2025.pdf` | Normative source for ISO 13849-1:2023 / 2025 local copy. Use for safety function specification, PLr, SRP/CS design, Category B/1/2/3/4, MTTFD, DC, CCF, systematic failures, software based manual parameterization, SRESW/SRASW, validation, technical documentation, and information for use. |

The PDF metadata identifies the document title as `ISO 13849-1:2023`. The local file name uses `2025`; treat it as the local 2025-provided copy of ISO 13849-1:2023 unless the user supplies a different publication note.

### IEC 61508 source material

The broader repository also contains IEC 61508-related materials under `standard/`:

| File | Use |
|---|---|
| `standard/IEC 61508-1 2010.docx` | Functional safety lifecycle, management, documentation, verification, validation context |
| `standard/IEC 61508-2 2010.docx` | E/E/PE hardware safety integrity, architectural constraints, dangerous failure measures |
| `standard/IEC 61508-3 2010.docx` | Software safety lifecycle, systematic capability, verification and validation for safety software |
| `standard/IEC 61508-4 2010.docx` | Terms, definitions, abbreviations |
| `standard/IEC 61508-5 2010.docx` | Examples and methods for determining safety integrity levels |
| `standard/IEC 61508-6 2010.docx` | Calculation and application guidance for IEC 61508-2 and IEC 61508-3 |
| `standard/IEC 61508-7 2010.docx` | Overview of techniques and measures |
| `standard/IEC TS 61508-3-1-2016.docx` | Software-related technical specification material |
| `standard/IEC TS 61508-3-2 2024.docx` | Software-related technical specification material |
| `standard/IEC TR 61508-3-3 2025.docx` | Software-related technical report material |
| `standard/IEC 61508 & Functional Safety-2022.pdf` | Secondary functional safety guide material |
| `standard/Final_CSA_IEC_61508_Guidebook.pdf` | Secondary IEC 61508 guide material |

## Current Source Gaps

- ISO 13849-1 source material is now available through `.aiMotion/agent/function-safety-agent/reference/standard/ISO13849-1_2025.pdf`.
- ISO 13849-2 source material was not found during this update. Treat detailed validation fault-list claims as topic-level guidance unless ISO 13849-2 or an authorized internal summary is added.

## Citation Discipline

- Do not reproduce long passages from standards.
- Do not cite exact clause numbers unless verified from an available source in the current task.
- Prefer part/topic references such as `IEC 61508-2 hardware safety integrity` or `ISO 13849-1:2023 Clause 6 design considerations / Category 3 / DCavg / CCF`.
- When source files are unavailable or unread, say so and give a topic-level interpretation.