# English generation prompt — compile only after source grounding

Replace all bracketed fields internally before generation. This prompt is not a default extra user deliverable. Pass the content through the actual available image tool; do not paste unsupported API arguments.

---

Create ONE polished, publication-quality research figure for [FIGURE_SCOPE: default the overall framework]. The final visual must combine the refined visual language of the supplied style references with the exact technical content below. This is a method figure, not a promotional poster and not a dense implementation flowchart.

DELIVERABLE AND CANVAS
Use [WIDTH] × [HEIGHT] pixels, [ASPECT_RATIO], white background, clean edges, sharp readable labels, generous but purposeful whitespace, restrained pastel fills, consistent rounded module boxes, subtle tensor depth, and thin high-contrast connectors. Request the highest genuinely supported resolution; do not add a visible “4K” label. Leave enough space for labels to remain legible at [TARGET_PRINT_WIDTH] mm print width. Produce one coherent figure, not a collage of different design alternatives.

VISUAL REFERENCES
Use [PRIMARY_STYLE_IMAGE] as the main guide for palette, hierarchy, line grammar and spacing, and [OPTIONAL_SECONDARY_STYLE_IMAGE] only for [SPECIFIC_DETAIL]. Reference images are STYLE ONLY. Their modules, formulas, topology, stage counts, data, captions and claimed results are not evidence for this method. Do not reproduce source watermarks, logos or article titles.

TECHNICAL SOURCE OF TRUTH
The diagram must depict exactly:
[VERIFIED_HIGH_LEVEL_STORY]
[VERIFIED_NODES_WITH_LABELS_AND_ROLES]
[DIRECTED_EDGES: exact origin, destination, relationship, shared vs separate parameters]
[CORE_FORMULAS_AND_SYMBOLS: preserve verbatim]
[FROZEN_VS_TRAINABLE_AND_TRAINING_ONLY_INFORMATION]
[CONFIRMED_STAGE_COUNTS_AND_DIMENSIONS_WHERE_NEEDED]

LAYOUT
Main reading path: [INPUT → CORE MECHANISM → OUTPUT, with real branches].
Use [ZERO_TO_THREE] local mechanism insets only where they clarify the contribution: [INSET_DESCRIPTIONS]. The insets must connect to the relevant parent module unambiguously. Do not invent a separate serial module when the operation is an internal weight reparameterization. Keep parameter-space computations distinct from activation-space computations. Show shared parameters explicitly without falsely implying independent networks or a single execution.

LABEL AND SYMBOL LOCK
Use these exact labels: [LABEL_LIST]. Use these exact formulas: [FORMULA_LIST]. Do not rename the method, expand acronyms speculatively, drop subscripts, swap matrix order or change normalization axes. Use [LANGUAGE] for all labels. Prefer concise labels, consistent typography and one small legend only when necessary.

SCIENTIFIC ASSETS
Use only [APPROVED_ASSET_LIST] for real samples, predictions or ground truth. When real outputs are not available, use minimal conceptual illustrations explicitly labeled “schematic”, never fabricated results labeled GT or predictions. Do not add performance values, SOTA claims, measurements or accuracy comparisons.

STRICT EXCLUSIONS
Do not add [METHOD_SPECIFIC_UNSUPPORTED_MECHANISMS]. Do not add decorative modules, symmetric feedback, attention, frequency transforms, extra stages, multi-scale supervision or deployment claims unless explicitly present in the source-of-truth section. Do not turn shared weights into separate class-specific adapters. Do not use an equation as a decorative approximation.

FINAL CHECK
Before completing, ensure the output tells the intended research story at a glance, all required nodes and labels appear exactly once where intended, every arrow lands on the correct module, shared/frozen/trainable semantics are consistent, and all formulas are readable. Favor a beautiful, technically faithful single final figure over unnecessary text or visual complexity.
