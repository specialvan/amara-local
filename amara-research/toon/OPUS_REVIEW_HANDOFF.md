# OPUS REVIEW HANDOFF - toon research package

Date: 2026-06-07

This is the review entry for `amara-research/toon/`. It is separate from the root MCP backend research package.

## Scope

- Reviews UE5 toon/anime production-line research, local reproduction evidence, and the proposed `amara_local` implementation handoff.
- Treats public studio and vendor cases as production patterns unless the source proves final-frame UE usage.
- Treats local UE evidence as gated proof only for the exact reported capability and boundary.
- Does not claim final toon quality, project-owned visible Niagara, populated Sim Cache playback, or commercial asset clearance.

## Read Order

1. `README.md`
2. `11-research-coverage-and-decision-audit.md`
3. `12-local-environment-probe.md`
4. `15-production-vfx-landing-priority-stack.md`
5. `17-2026-market-pipeline-addendum.md`
6. `07-amara-local-implementation-handoff.md`
7. `source-registry.md`
8. `claim-register.seed.json`

## Follow-Up Review

- Initial Opus review: `../../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package.md`
- Response and fixed-gate evidence: `../../claude-review/amara-research-toon/2026-06-06/opus-review-toon-research-package-response.md`
- Closure checklist for second-pass review: `reviews/opus/2026-06-06-toon-review-closure.md`

## Verification

```bash
python toon/validate_toon_package.py
python -m pytest toon/test_validate_toon_package.py -q
python -m json.tool toon/claim-register.seed.json
python -m json.tool toon/ue_texture_card_layer_split.latest.json
python -m json.tool toon/ue_flipbook_tile_policy.latest.json
python -m json.tool toon/ue_flipbook_atlas_source.latest.json
python -m json.tool toon/ue_flipbook_atlas_material_import.latest.json
python -m json.tool toon/ue_flipbook_atlas_frame_index_material.latest.json
python -m json.tool toon/ue_flipbook_atlas_frame_index_state_mrq.schema.json
python -m json.tool toon/ue_flipbook_atlas_frame_index_state_mrq.latest.json
python -m json.tool toon/ue_flipbook_atlas_runtime_playback_mrq.schema.json
python -m json.tool toon/ue_flipbook_atlas_runtime_playback_mrq.latest.json
python -m json.tool toon/ue_flipbook_atlas_sequencer_parameter_mrq.schema.json
python -m json.tool toon/ue_flipbook_atlas_sequencer_parameter_mrq.latest.json
python -m json.tool toon/ue_flipbook_atlas_render_budget.schema.json
python -m json.tool toon/ue_flipbook_atlas_render_budget.latest.json
python -m json.tool toon/vfx_candidate_registry.seed.json
```

## Review Focus

- Confirm every claim evidence ID exists in `source-registry.md`.
- Confirm S17, S19, and S23 remain described as nonblack 2D-layer MRQ/hash evidence, not final toon output.
- Confirm S24 remains described as outside-Unreal beauty/debug proxy split manifest evidence with `new_frames_rendered=0`, not true UE render layers, AOV output, production compositing quality, flipbook playback, visible Niagara, runtime Data Channel receipt, or final toon quality.
- Confirm S25 remains described as outside-Unreal planned flipbook tile policy evidence with `generated_atlas_count=0`, `playback_verified=false`, and `new_frames_rendered=0`, not generated atlas, Flipbook Baker output, UE material playback, MRQ output, runtime Data Channel receipt, visible Niagara, or final toon quality.
- Confirm S26 remains described as outside-Unreal generated atlas source PNG/hash evidence with `generated_atlas_count=2`, `ue_imported=false`, `playback_verified=false`, `baker_output=false`, and `mrq_frames_rendered=0`, not UE import, Flipbook Baker output, UE material playback, MRQ output, runtime Data Channel receipt, visible Niagara, or final toon quality.
- Confirm S27 remains described as UE atlas Texture2D import/material parameter binding evidence with `texture_imports_created=2`, `materials_bound_in_ue=2`, `atlas_parameter_binding_count=2`, `playback_verified=false`, `frames_rendered=0`, and `mrq_frames_rendered=0`, not flipbook playback, MRQ output, runtime Data Channel receipt, visible Niagara, true render layers/AOV, production compositing quality, or final toon quality.
- Confirm S28 remains described as static atlas-backed 2D card command-line MRQ PNG/hash evidence with `frames_rendered=1`, `mrq_frames_rendered=1`, `visible_card_count=2`, `playback_verified=false`, and `frame_index_driven=false`, not flipbook playback, frame-index animation, runtime Data Channel receipt, visible Niagara, true render layers/AOV, production compositing quality, or final toon quality.
- Confirm S29 remains described as frame-index atlas material graph/parameter setup evidence with `frame_index_material_count=2`, `frame_index_graph_bound_count=2`, `frame_index_parameter_binding_count=2`, `playback_verified=false`, `frames_rendered=0`, and `mrq_frames_rendered=0`, not flipbook playback, rendered frame-index animation, runtime Data Channel receipt, visible Niagara, true render layers/AOV, production compositing quality, or final toon quality.
- Confirm S30 remains described as two discrete FrameIndex state-delta command-line MRQ frames with `frames_rendered=2`, `mrq_frames_rendered=2`, `unique_output_hash_count=2`, `frame_index_state_delta_verified=true`, `sequencer_animation_verified=false`, and `render_layer_aov_output=false`; `playback_verified=true` is only the narrow state-delta evidence label, not continuous Sequencer-driven animation, runtime Data Channel receipt, visible Niagara, true render layers/AOV, production compositing quality, or final toon quality.
- Confirm S31 remains described as single-job runtime time-driven atlas playback command-line MRQ frames with `frames_rendered=2`, `mrq_frames_rendered=2`, `unique_output_hash_count=2`, `runtime_playback_verified=true`, `single_mrq_job_verified=true`, `frame_index_values=[0,1]`, `sequencer_animation_verified=false`, and `render_layer_aov_output=false`; it is not Sequencer-driven material parameter animation, runtime Data Channel receipt, visible Niagara, true render layers/AOV, production compositing quality, or final toon quality.
- Confirm S32 remains described as single-job Sequencer material-parameter driven atlas playback command-line MRQ frames with `frames_rendered=2`, `mrq_frames_rendered=2`, `unique_output_hash_count=2`, `sequencer_animation_verified=true`, `material_parameter_keyframes_verified=true`, `single_mrq_job_verified=true`, and `frame_index_values=[0,1]`; it is not runtime Data Channel receipt, visible Niagara, true render layers/AOV, production compositing quality, or final toon quality.
- Confirm S33 remains described as an outside-Unreal render-budget manifest over existing S31/S32 MRQ playback evidence with `source_gate_count=2`, `frames_rendered=4`, `mrq_job_count=2`, `output_hash_count=4`, `unique_output_hash_count=2`, `output_total_bytes=421734`, `elapsed_seconds=1.03`, and `new_frames_rendered=0`; it is not a new render, runtime Data Channel receipt, visible Niagara, true render layers/AOV, production compositing quality, or final toon quality.
- Confirm S11 remains a C++ wrapper source plus local toolchain blocker, not compiled wrapper evidence.
- Confirm S18A remains proxy/cache governance and Sequencer binding evidence, not real FBX or Alembic import.
- Confirm S18 Data Channel work remains payload/listener contract evidence at the level reported in `ue_ndc_toon_impact_bridge.latest.json`.
- Confirm S23 remains texture-backed 2D card MRQ/hash evidence, not final toon quality, flipbook playback, visible Niagara, runtime Data Channel receipt, or final-frame readiness.
- Confirm S25 remains an outside-Unreal planned flipbook tile policy manifest over S20/S23/S24 evidence, not generated atlas, Flipbook Baker output, UE material playback, MRQ output, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Confirm S26 remains an outside-Unreal generated atlas source manifest over S20/S25 evidence, not UE Texture2D import, Flipbook Baker output, UE material playback, MRQ output, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Confirm S27 remains a UE Texture2D/material binding gate over S26 atlas hashes, not a playback, MRQ, render-layer, Data Channel, Niagara visibility, or final-quality gate.
- Confirm S28 remains a static atlas-card MRQ gate over S27 atlas material bindings, not playback, frame-index animation, render-layer, Data Channel, Niagara visibility, or final-quality evidence.
- Confirm S29 remains a material graph setup gate over S27/S28 atlas evidence, not playback, MRQ output, render-layer, Data Channel, Niagara visibility, or final-quality evidence.
- Confirm S30 remains a runtime material state-delta MRQ gate over S29 frame-index material evidence, not Sequencer animation, render-layer/AOV, Data Channel, Niagara visibility, or final-quality evidence.
- Confirm S31 remains a runtime material time-node playback MRQ gate over S29/S30 atlas evidence, not Sequencer parameter animation, render-layer/AOV, Data Channel, Niagara visibility, or final-quality evidence.
- Confirm S32 remains a Sequencer material parameter MRQ gate over S29/S31 atlas evidence, not render-layer/AOV, Data Channel, Niagara visibility, or final-quality evidence.
- Confirm S33 remains a governance/reporting gate over S31/S32 render-budget blocks and output hashes, not render-layer/AOV, Data Channel, Niagara visibility, or final-quality evidence.
- Confirm `amara_local` recommendations are implementable without committing third-party assets.

## 2026-06-07 Validation Delta

- S20 texture-source validation now requires `transparent_pixels` plus consistent alpha pixel totals in PNG metadata, so source PNG/hash evidence cannot drop alpha coverage silently.
- Added a source-bound S21 validator plus `ue_texture_material_adherence.latest.json` for texture/material adherence manifests. It accepts only outside-Unreal, project-owned source/hash, planned material binding evidence.
- S21 material bindings must mirror the matched source output `image_metadata`; binding-level alpha coverage cannot drift from the source PNG/hash record.
- S21 source-report counts must match the current source output and binding lists, so stale S20 rollups cannot make an adherence manifest look more complete than it is.
- The S21 validator rejects transparent-source loss, UE Texture2D import overclaims, and UE material-binding overclaims.
- Added S22 `ue_texture_material_import` validation and latest evidence. It accepts UE-side Texture2D import/material-instance parameter binding only when the S21 source bindings, source hashes, texture assets, parent materials, material instances, and summary counts agree.
- S22 now claims two UE Texture2D assets and two bound material instances, but still does not claim Sequencer/card placement, MRQ output, flipbook playback, rendered-frame quality, visible Niagara, or final toon compositing.
- Added S23 `ue_texture_card_mrq` validation and latest evidence. It accepts texture-backed 2D card MRQ evidence only when S22 source hashes/material bindings are current, two card bindings exist, two material instances are applied, command-line MRQ succeeds, and the output PNG hash/pixel analysis is nonblack with both focus/slash regions visible.
- S23 now claims one texture-backed command-line MRQ PNG/hash frame (`4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`), but still does not claim final toon compositing quality, beauty/debug render-layer split, flipbook playback, visible project-owned Niagara, runtime Data Channel receipt, or final-frame readiness.
- Added S24 `ue_texture_card_layer_split` validation and latest evidence. It accepts an outside-Unreal proxy split only when S23 and S19 source reports are current, one beauty proxy and one debug proxy exist, both carry valid output hashes, and `new_frames_rendered=0`.
- S24 now claims a beauty/debug proxy split manifest over existing S23/S19 frames: `beauty_proxy` SHA-256 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747` and `debug_proxy` SHA-256 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`. It still does not claim true UE render layers, AOV output, production compositing quality, flipbook playback, visible project-owned Niagara, runtime Data Channel receipt, or final toon quality.
- Added S25 `ue_flipbook_tile_policy` validation and latest evidence. It accepts planned tile policy only when S20 source hashes, S23 texture-card MRQ evidence, and S24 proxy split evidence are current, two primitive policies exist, tile dimensions fit the source textures, and atlas/playback/render counters remain zero or false.
- S25 now claims a planned flipbook tile policy manifest: both source textures use `4x4` tiles at `128x128`, `12` fps, planned frame counts `8` and `6`, with `generated_atlas_count=0`, `playback_verified=false`, and `new_frames_rendered=0`. It still does not claim generated atlas texture, Flipbook Baker output, UE material playback, MRQ output, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Added S26 `ue_flipbook_atlas_source` validation and latest evidence. It accepts generated atlas source PNG/hash evidence only when S20 source hashes and S25 policy hashes are current, two atlas files exist, atlas dimensions match the S25 `4x4`/`128x128` tile policy, and UE import/playback/Baker/MRQ counters remain false or zero.
- S26 now claims two outside-Unreal atlas source PNG/hash files: focus atlas SHA-256 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe` and sword slash atlas SHA-256 `c557f9ad3a7bc761de6135078c12e3579c50cec4d511be7c7c814bc9fd908b7b`, with `generated_atlas_count=2`, `ue_imported=false`, `playback_verified=false`, `baker_output=false`, and `mrq_frames_rendered=0`. It still does not claim UE Texture2D import, Flipbook Baker output, UE material playback, MRQ output, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Added S27 `ue_flipbook_atlas_material_import` validation, UE probe script, and latest evidence. It accepts atlas material import evidence only when the linked S26 atlas hashes are current, two atlas Texture2D assets exist, two material instances are bound, and `FlipbookTexture` plus `FlipbookColumns`/`FlipbookRows`/`FlipbookFrameCount`/`FlipbookFPS` are recorded without playback or MRQ overclaims.
- S27 now claims UE atlas Texture2D import/material parameter binding only: `texture_imports_created=2`, `materials_bound_in_ue=2`, `atlas_parameter_binding_count=2`, `playback_verified=false`, `frames_rendered=0`, and `mrq_frames_rendered=0`. It still does not claim flipbook playback, MRQ output, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Added S28 `ue_flipbook_atlas_card_mrq` validation, setup probe script, command-line MRQ executor, and latest evidence. It accepts static atlas-card MRQ evidence only when S27 atlas material bindings are current, two material instances are applied to cards, command-line MRQ writes output hashes, and decoded pixel analysis sees both focus/slash color regions without playback or frame-index overclaims.
- S28 now claims one static atlas-backed command-line MRQ PNG/hash frame (`24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`) with `frames_rendered=1`, `mrq_frames_rendered=1`, `visible_card_count=2`, `playback_verified=false`, and `frame_index_driven=false`. It still does not claim flipbook playback, frame-index animation, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Added S29 `ue_flipbook_atlas_frame_index_material` validation, UE probe script, schema, source-registry entry, and latest evidence. It accepts graph-bound evidence only when S27/S28 source reports are current, two `*_FrameIndex` parent materials and material instances exist, frame-index material graph nodes are recorded, and `FrameIndex` plus atlas texture/layout parameters are bound without playback or render overclaims.
- S29 now claims two frame-index atlas material graph setups with `frame_index_graph_bound_count=2` and `frame_index_parameter_binding_count=2`; it keeps `playback_verified=false`, `frames_rendered=0`, and `mrq_frames_rendered=0`. It still does not claim flipbook playback, rendered frame-index animation, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Added S30 `ue_flipbook_atlas_frame_index_state_mrq` validation, UE setup probe script, command-line MRQ executor, schema, source-registry entry, and latest evidence. It accepts state-delta MRQ evidence only when S29 graph evidence is current, two material instances are applied to cards, runtime dynamic material instances set discrete `FrameIndex` states in `-game`, command-line MRQ succeeds, and the output hashes/pixel stats are unique and nonblack.
- S30 now claims two discrete FrameIndex state-delta command-line MRQ PNG/hash frames: SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` and `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`, with `frames_rendered=2`, `mrq_frames_rendered=2`, `unique_output_hash_count=2`, and `frame_index_state_delta_verified=true`. It keeps `sequencer_animation_verified=false` and `render_layer_aov_output=false`, and it still does not claim continuous Sequencer-driven animation, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Added S31 `ue_flipbook_atlas_runtime_playback_mrq` validation, UE setup probe script, command-line MRQ executor, schema, source-registry entry, claim-register entry, and latest evidence. It accepts runtime playback MRQ evidence only when S29 graph evidence and S30 state-delta evidence are current, two runtime time-driven material instances are applied to cards, the sequence has no material parameter tracks, a single command-line MRQ job succeeds, and output hashes/pixel stats plus frame-index estimates prove a delta.
- S31 now claims two single-job runtime time-driven atlas playback command-line MRQ PNG/hash frames: SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` and `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`, with `frames_rendered=2`, `mrq_frames_rendered=2`, `unique_output_hash_count=2`, `runtime_playback_verified=true`, `single_mrq_job_verified=true`, and `frame_index_values=[0,1]`. It keeps `sequencer_animation_verified=false` and `render_layer_aov_output=false`, and it still does not claim Sequencer-driven material parameter animation, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.
- Added S32 `ue_flipbook_atlas_sequencer_parameter_mrq` validation, UE setup probe script, command-line MRQ executor, schema, source-registry entry, claim-register entry, and latest evidence. It accepts Sequencer parameter MRQ evidence only when S29 graph evidence and S31 runtime playback evidence are current, two Sequencer material parameter tracks key `FrameIndex` through 0/1, one command-line MRQ job succeeds, and output hashes/pixel stats plus frame-index estimates prove a delta.
- S32 now claims two single-job Sequencer material-parameter driven atlas playback command-line MRQ PNG/hash frames: SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` and `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`, with `frames_rendered=2`, `mrq_frames_rendered=2`, `unique_output_hash_count=2`, `sequencer_animation_verified=true`, `material_parameter_keyframes_verified=true`, `single_mrq_job_verified=true`, and `frame_index_values=[0,1]`. It keeps `runtime_data_channel_receipt=false`, `visible_niagara=false`, `render_layer_aov_output=false`, and `final_toon_quality_verified=false`.
- Added S33 `ue_flipbook_atlas_render_budget` validation, outside-Unreal manifest generator, schema, source-registry entry, claim-register entry, and latest evidence. It accepts render-budget evidence only when S31/S32 source summaries and render-budget blocks are current, output record hashes/sizes agree with the source reports, aggregate frame/hash/byte/time counts match, and downstream overclaim flags remain false.
- S33 now claims a render-budget manifest over existing S31/S32 playback reports: `source_gate_count=2`, `frames_rendered=4`, `mrq_frames_rendered=4`, `mrq_job_count=2`, `output_hash_count=4`, `unique_output_hash_count=2`, `output_total_bytes=421734`, `elapsed_seconds=1.03`, `average_seconds_per_frame=0.258`, `max_seconds_per_frame=0.271`, and `new_frames_rendered=0`. It still does not claim runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, project-owned visible Niagara, or final toon quality.
## Open Decision For Opus

S20 should stay aligned with the current roadmap language: render-budget manifest and private sample topology review. The removed `impact_slash_timing_bridge` file set is not a current package claim unless a future probe lands with schema, report, script, and claim coverage.
