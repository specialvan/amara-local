# 成熟 UE 动漫 VFX 方案本地落地优先级

日期：2026-06-08

本文继续深挖“市面成熟 UE 动漫/风格化动画生产线里，哪些 VFX 方案可以转成本地工程复现”。它不重复厂商清单，而是把公开产线模式、官方 UE 能力、私有样本/采购边界和本机 S0-S67 证据合并成一个落地优先级。

## 结论先行

1. **下一步不是继续找更多特效包，而是先完成可审计镜头工厂。** S17-S36 已把 command-line MRQ visibility、2D card/texture/flipbook evidence、render budget、UE/MRQ layer output、MRQ callback manifest 与 NDC impact-frame reuse 串成可审计路径；S45-S49 已把 Movie Graph 路线推进到 graph-bound、callback receipt/output-hash、governed beauty/debug output、single-graph topology 与 single-graph execution；S50 已补 production compositing semantics manifest；S51 已补 outside-Unreal reference composite PNG/hash；S52 已补 review packet；S53 已补 blocking quality criteria manifest；S54 已补 pending human-review slot manifest；S55 已补 human-review request package；S56 已补 blank human-review result intake package；S57 已补 blank/incomplete human-review result validation blocker；S59 已补 UE-internal production compositing validation blocker snapshot；S60/S61/S62 已补 executor source、live preflight 与 target graph topology/queue-bound readiness；S63 已补 UE-internal Movie Graph composite execution/output-hash evidence；S64 已补 post-output production-validation blocker；S58 已补 S44 后的 no-retry C++ toolchain inventory blocker。P0 现在应继续补 completed human art-direction review result、production compositing validation over S63/S64 output evidence，或先解决 UE 5.8 C++ toolchain 再做 Data Channel runtime write/receipt + impact-frame render，同时保留最终质量边界。
2. **成熟样本给出的强信号是 hybrid layer stack。** A-COM 把 Sequencer master edit、Niagara particle simulation、Image Plate/2D FX 和 render 组织放在同一个样本工程里；这比“纯 Niagara 复刻所有手绘 FX”更接近动漫镜头现实。
3. **project-owned visible Niagara 仍是最大工程缺口。** S9 只证明 template-derived Niagara 在 editor/D3D12 下可获得 1 帧 immediate Sim Cache；S10/S11 说明 project-owned Niagara authoring 已到 asset shell 与 C++ wrapper source，但 wrapper 被本机 MSVC toolchain 阻塞。未解除 S11 前，不应声称本地已有可见 project-owned toon FX。
4. **一人复利的最高 ROI 是四件事：MRG manifest、2D FX layer、Sim Cache/Flipbook、Data Channels。** 它们分别解决验收证据、动漫手绘层、重 FX 可重复性、高频事件聚合，且都能用 schema/manifest 管住 license 与 rollback。
5. **A-COM、Niagara Examples、Game Animation Sample 都应先私有导入/拆解，不进入公开资产。** 它们能提供工程拓扑、命名、timing 和系统组织参考；project-owned 产物应该是参数 schema、preview map、manifest、重写后的 primitive，而不是第三方 `.uasset` 本体。

S37 补充：在 S36 reuse manifest 之后，[ue_ndc_runtime_write_receipt_probe.latest.json](ue_ndc_runtime_write_receipt_probe.latest.json) 已在 UE 5.8 内确认 NDC runtime Python surface 可见，并执行一次 write/read-count attempt；当前 `write_to_niagara_data_channel` 返回 `None`，`runtime_data_channel_read_count=0`，所以 evidence 仍是 `ndc_runtime_write_read_surface_blocked`，不是 payload write success、runtime receipt 或 impact-frame render。

S38 补充：在 S37 blocker 之后，[ue_ndc_runtime_context_diagnostics.latest.json](ue_ndc_runtime_context_diagnostics.latest.json) 已在 UE 5.8 内记录 NDC method docstrings、context struct probes 与 `NDC_ToonImpact` asset property probes；`layout_signal_count=0`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`，所以 evidence 仍是 diagnostics/no-receipt，不是 runtime payload write、receipt 或 impact-frame render。

S39 补充：[ue_ndc_runtime_layout_reference_probe.latest.json](ue_ndc_runtime_layout_reference_probe.latest.json) 已在 UE 5.8 内把 `NiagaraDataChannelReference` 的 `data_channel` / `custom_access_context` / `access_context` 与 search `location` / `override_location` 设置成功；但 zero-count writer allocation 仍返回 `None`，`runtime_writer_created=false`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`。这证明 reference/search context 可配置但不是 writer/receipt 充分条件。

S40 补充：[ue_ndc_runtime_asset_internals_probe.latest.json](ue_ndc_runtime_asset_internals_probe.latest.json) 已在 UE 5.8 内确认 `NiagaraDataChannelHandler` class surface 可见，并暴露 `get_data_channel_reader` / `get_data_channel_writer` 等方法名；但该 class 为 abstract，`NDC_ToonImpact.data_channel` 仍为 null，asset property probes 未暴露 handler/layout/variable internals，`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`。这证明 handler surface 可见但仍不是 writer/receipt 充分条件。

S41 补充：[ue_ndc_runtime_handler_context_probe.latest.json](ue_ndc_runtime_handler_context_probe.latest.json) 已在 UE 5.8 内基于 S40 handler surface 测试 world/subsystem/asset acquisition surfaces；`world_context_attempt_count=2`、`handler_acquisition_attempt_count=18`，但 `handler_acquired=false`、`zero_count_writer_attempted=false`、`runtime_writer_created=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`。这证明当前 Python 可测 context path 未取得 handler，下一步应转向 non-legacy runtime path、Blueprint/C++ helper 或 engine-side handler acquisition route。

S42 补充：[ue_ndc_runtime_source_route_map.latest.json](ue_ndc_runtime_source_route_map.latest.json) 已在 Unreal 外扫描本机 UE 5.8 Niagara source，并把 S37-S41 blocker 串到 source-backed route map；`highest_evidence_level=ndc_runtime_source_route_map_cpp_helper_candidate`、`recommended_route_id=cpp_raw_channel_create_writer`、`required_source_file_count=4`、`route_candidate_count=4`、`raw_channel_create_writer_detected=true`、`asset_get_route_detected=true`、`pcg_sample_detected=true`，但 `runtime_payload_write_attempted=false`、`runtime_writer_created=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`。这证明 S43 helper source 应通过 `UNiagaraDataChannelAsset::Get()` + `UNiagaraDataChannelLibrary::CreateDataChannelWriter` 走 raw-channel writer route；它不是 writer allocation、payload write success、runtime receipt 或 impact-frame render。

S43 补充：[ue_ndc_runtime_cpp_helper_source.latest.json](ue_ndc_runtime_cpp_helper_source.latest.json) 已把 S42 raw-channel route 写入 project plugin helper source；`highest_evidence_level=ndc_runtime_cpp_helper_source_authored_toolchain_blocked`、`helper_function_name=ProbeNdcRawChannelWriterRouteJson`、`required_symbol_count=14`、`raw_asset_get_call_detected=true`、`create_writer_call_detected=true`、`positive_count_guard_detected=true`，但 `compiled_helper_available=false`、`python_function_available=false`、`runtime_writer_created=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`。这把下一步从“实现 helper source”推进为“解决 UE 5.8 C++ toolchain、启用/编译 plugin、暴露 helper，然后用 positive Count 做 writer/receipt gate”；它不是 compiled helper availability、Python exposure、writer allocation、payload write success、runtime receipt 或 impact-frame render。

S44 补充：[ue_ndc_runtime_cpp_helper_build.latest.json](ue_ndc_runtime_cpp_helper_build.latest.json) 已直接执行 `RunUAT BuildPlugin` 构建 `AmaraToonNiagaraAuthoring`；`highest_evidence_level=ndc_runtime_cpp_helper_buildplugin_toolchain_blocked`、`build_attempted=true`、`build_succeeded=false`、`build_exit_code=6`、`ubt_invoked=true`、`toolchain_blocker_detected=true`、`banned_msvc_range_detected=true`，但 `helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_writer_created=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`。这把下一步从“需要尝试 build”推进为“必须安装或指向 UE 5.8 支持的 C++ toolchain 后重跑 BuildPlugin”；它不是 helper compilation reached、compiled helper availability、Python exposure、writer allocation、payload write success、runtime receipt 或 impact-frame render。

S58 补充：[ue_ndc_runtime_cpp_toolchain_inventory.latest.json](ue_ndc_runtime_cpp_toolchain_inventory.latest.json) 已在 Unreal 外读取 S44 BuildPlugin blocker 并盘点本机 C++ toolchain；`highest_evidence_level=ndc_runtime_cpp_toolchain_inventory_toolchain_blocked`、`installed_msvc_version_count=2`、`banned_msvc_version_count=1`、`supported_msvc_version_found=false`、`required_toolchain_hint=14.50.35717`、`clang_cl_found=false`、`build_attempted=false`、`helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0`。这把下一步从“立即重跑 BuildPlugin”收窄为“先安装或指向 UE 5.8 支持的 C++ toolchain”；它不是 BuildPlugin retry、helper compilation、Python exposure、writer allocation、payload write success、runtime receipt 或 impact-frame render。

S45 补充：[ue_mrg_callback_execution_probe.latest.json](ue_mrg_callback_execution_probe.latest.json) 已在 UE 5.8 内创建 `/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe` Movie Graph config asset，绑定 `MovieGraphExecuteScriptNode` 到 `AmaraToonS45MovieGraphCallback` Python callback class，并把 graph preset 绑定到 queue job；`highest_evidence_level=mrg_execute_script_node_graph_bound_no_render`、`graph_config_asset_created=true`、`execute_script_node_created=true`、`python_callback_class_registered=true`、`execute_script_node_script_bound=true`、`graph_preset_bound_to_queue_job=true`、`queue_job_created=true`，但 `render_requested=false`、`movie_graph_callback_executed=false`、`callback_receipt_written=false`、`callback_record_count=0`、`frames_rendered=0`、`mrg_aov_output=false`。这把 render frontier 从“需要创建 callback asset/graph binding”推进到后续 S46 queue attempt；它不是 callback execution、callback receipt、MRG AOV output、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S46 补充：[ue_mrg_queue_execution_probe.latest.json](ue_mrg_queue_execution_probe.latest.json) 已在 UE 5.8 `-game` command-line 路径中注册 `AmaraToonS46MovieGraphQueueExecutor`，加载 S45 graph preset，使用 `MovieGraphPipeline` + `MovieGraphInitConfig` 初始化 graph-backed job，并覆盖 Movie Graph output directory；`highest_evidence_level=mrg_queue_callback_receipt_output_hashes`、`pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`graph_output_directory_overridden=true`、`job_created=true`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=2`、`output_hash_count=2`、`unique_output_hash_count=1`、`mrg_aov_output=true`。这把 render frontier 从“执行 queue job”推进到 single render-layer/MRG AOV callback receipt/output-hash probe；它不是 multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S47 补充：[ue_mrg_beauty_debug_output_probe.latest.json](ue_mrg_beauty_debug_output_probe.latest.json) 已在 UE 5.8 `-game` command-line 路径中注册 `AmaraToonS47MovieGraphBeautyDebugExecutor`，复用 S45 graph preset 和 S34 beauty/debug layer jobs，路由 callback receipt，并输出 4 个 PNG/hash；`highest_evidence_level=mrg_beauty_debug_callback_receipt_output_hashes`、`pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`layer_count=2`、`callback_record_count=8`、`frames_rendered=4`、`new_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=306593`、`governed_beauty_debug_output=true`、`mrg_aov_output=true`。这把 render frontier 推进到 governed beauty/debug Movie Graph callback receipt and output-hash evidence across two layer jobs；它不是 single-graph multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S48 补充：[ue_mrg_single_graph_multilayer_aov_probe.latest.json](ue_mrg_single_graph_multilayer_aov_probe.latest.json) 已在 UE 5.8 commandlet 路径中创建 `/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe`，在一个 graph config 内配置 beauty/debug output/input branches、2 个 render-layer nodes、2 个 deferred render nodes、PNG output 与 `AmaraToonS45MovieGraphCallback` Execute Script binding，并绑定到 1 个 queue job；`highest_evidence_level=mrg_single_graph_multilayer_topology_bound_no_render`、`single_graph_config=true`、`job_count=1`、`output_branch_count=2`、`render_layer_node_count=2`、`beauty_branch_count=1`、`debug_branch_count=1`、`graph_preset_bound_to_queue_job=true`、`render_requested=false`、`callback_record_count=0`、`frames_rendered=0`、`output_hash_count=0`、`single_graph_multilayer_aov_output=false`、`multi_layer_production_aov_compositing=false`。这把 render frontier 推进到 single-graph multi-layer topology and queue-job binding；它不是 render execution、callback receipt、output hashes、production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S49 补充：[ue_mrg_single_graph_multilayer_execution_probe.latest.json](ue_mrg_single_graph_multilayer_execution_probe.latest.json) 已在 UE 5.8 `-game` command-line 路径中注册 `AmaraToonS49SingleGraphMultilayerExecutor`，执行 S48 single graph，路由 `AmaraToonS45MovieGraphCallback` receipt，并输出 4 个 role-labelled beauty/debug PNG/hash；`highest_evidence_level=mrg_single_graph_multilayer_callback_receipt_output_hashes`、`single_graph_config=true`、`job_count=1`、`jobs_created=1`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=4`、`new_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=1`、`beauty_layer_output_hash_count=2`、`debug_layer_output_hash_count=2`、`single_graph_multilayer_aov_output=true`、`mrg_aov_output=true`、`multi_layer_production_aov_compositing=false`。这把 render frontier 推进到 single-graph callback receipt/output-hash evidence；四张 PNG hash 相同，因此它不是 production AOV compositing、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S50 补充：[ue_mrg_production_compositing_semantics.latest.json](ue_mrg_production_compositing_semantics.latest.json) 已在 Unreal 外读取 S49 branch/callback/output-hash evidence，声明 `toon-mrg-production-compositing-semantics-v1` contract、beauty/debug layer order、blend intent 与 isolation criteria；`highest_evidence_level=mrg_production_compositing_semantics_manifest`、`layer_semantics_count=2`、`layer_isolation_contract=true`、`composite_strategy_declared=true`、`production_aov_compositing_semantics=true`、`multi_layer_production_aov_compositing=false`、`composite_output_rendered=false`、`composite_image_written=false`、`quality_reviewed=false`、`frames_rendered=4`、`new_frames_rendered=0`、`output_hash_count=4`。这把 render frontier 推进到 production compositing semantics；它不是 rendered composite output、runtime Data Channel receipt、visible Niagara、production compositing quality 或 final toon quality。

S51 补充：[ue_mrg_reference_composite_output.latest.json](ue_mrg_reference_composite_output.latest.json) 已在 Unreal 外读取 S50 semantics 与 S49 beauty/debug PNG source，写出 reference composite PNG/hash artifacts；`highest_evidence_level=mrg_reference_composite_output_png_hashes`、`composite_output_count=2`、`composite_output_rendered=true`、`composite_image_written=true`、`output_hash_count=2`、`unique_output_hash_count=2`、`source_layer_count=2`、`source_frames_consumed=4`、`frames_rendered=2`、`new_frames_rendered=2`、`quality_reviewed=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这把 render frontier 推进到 reference composite output PNG/hash validation；它不是 production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S52 补充：[ue_mrg_reference_composite_review_packet.latest.json](ue_mrg_reference_composite_review_packet.latest.json) 已在 Unreal 外读取 S51 reference composite outputs，写出 side-by-side source/composite contact sheet PNG/hash artifacts；`highest_evidence_level=mrg_reference_composite_review_packet_png_hashes`、`source_composite_count=2`、`review_packet_count=1`、`review_packet_written=true`、`review_packet_hash_count=1`、`review_panel_count=6`、`frames_review_ready=2`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这把 render frontier 推进到 review-packet packaging；它不是 production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S53 补充：[ue_mrg_reference_composite_quality_criteria.latest.json](ue_mrg_reference_composite_quality_criteria.latest.json) 已在 Unreal 外读取 S52 review packet，声明 5 条 blocking human-review criteria；`highest_evidence_level=mrg_reference_composite_quality_criteria_manifest`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`criteria_declared=true`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`primary_blocker=awaiting_human_art_direction_review`。这把 render frontier 推进到 review criteria contract；它不是 human review result、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S54 补充：[ue_mrg_reference_composite_human_review_manifest.latest.json](ue_mrg_reference_composite_human_review_manifest.latest.json) 已在 Unreal 外读取 S52 review packet 与 S53 criteria，创建 5 个 `pending_human_review` criterion slots；`highest_evidence_level=mrg_reference_composite_human_review_pending_manifest`、`source_gate_count=2`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`criterion_review_slot_count=5`、`pending_criterion_count=5`、`review_decision=pending`、`review_result_recorded=false`、`human_review_performed=false`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`primary_blocker=awaiting_human_art_direction_review_result`。这把 review frontier 推进到 pending slot manifest；它不是 human review result、human art-direction approval、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S55 补充：[ue_mrg_reference_composite_human_review_request_package.latest.json](ue_mrg_reference_composite_human_review_request_package.latest.json) 已在 Unreal 外读取 S52 review packet、S53 criteria 与 S54 pending slots，验证 packet hash，并写出 hash-verified Markdown request package；`highest_evidence_level=mrg_reference_composite_human_review_request_package`、`source_gate_count=3`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`requested_criterion_slot_count=5`、`review_request_package_count=1`、`review_request_package_written=true`、`review_decision=pending`、`review_result_recorded=false`、`human_review_performed=false`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这把 review frontier 推进到 reviewer-facing request package；它不是 human review result、human art-direction approval、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S56 补充：[ue_mrg_reference_composite_human_review_result_intake_package.latest.json](ue_mrg_reference_composite_human_review_result_intake_package.latest.json) 已在 Unreal 外读取 S55 request package，验证 request package hash，并写出 blank human-review result intake package；`highest_evidence_level=mrg_reference_composite_human_review_result_intake_package`、`source_gate_count=1`、`upstream_source_gate_count=3`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`requested_criterion_slot_count=5`、`result_intake_row_count=5`、`result_intake_package_count=1`、`result_intake_package_written=true`、`review_decision=pending`、`review_result_recorded=false`、`human_review_performed=false`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。这把 review frontier 推进到 blank result-intake template；它不是 human review result、human art-direction approval、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S63 补充：[ue_mrg_ue_internal_composite_execution.latest.json](ue_mrg_ue_internal_composite_execution.latest.json) 已在 UE 5.8 `-game` command-line Python host executor 路径中执行 S60 UE-internal Movie Graph composite route，并把 graph output directory 覆盖到 `outputs/toon/mrq/s60`；`highest_evidence_level=mrg_ue_internal_composite_execution_output_hashes`、`graph_output_directory_overridden=true`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`ue_internal_composite_output_available=true`、`frames_rendered=2`、`output_hash_count=2`。两张 PNG hash 相同，均为 `91cd4265e8a021ce032c98ec73a2301f771eef857201733f5907a6f96b9b5851`。这把 MRG output frontier 推进到 UE-internal output-hash evidence；它不是 completed human review、production compositing validation、runtime Data Channel receipt、visible Niagara 或 final toon quality。

S64/S65/S66/S67 补充：[ue_mrg_ue_internal_composite_production_validation_blocker.latest.json](ue_mrg_ue_internal_composite_production_validation_blocker.latest.json) 已把 S63 output availability 记录为 post-output production-validation blocker；[ue_mrg_ue_internal_composite_production_validation_request_package.latest.json](ue_mrg_ue_internal_composite_production_validation_request_package.latest.json) 又把 S63/S64 evidence 导出成 hash-verified validator-facing request package；[ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json](ue_mrg_ue_internal_composite_production_validation_result_intake_package.latest.json) 把 S65 request 导出成 hash-verified blank result-intake template；[ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json](ue_mrg_ue_internal_composite_production_validation_result_validation_blocker.latest.json) 再把 S66 blank intake 登记为 still blank/incomplete result-validation blocker。S67 记录 `highest_evidence_level=mrg_ue_internal_composite_production_validation_result_validation_blocker`、`source_output_hash_count=2`、`validation_request_package_count=1`、`requested_validation_slot_count=4`、`result_intake_row_count=4`、`completed_result_row_count=0`、`blocking_incomplete_row_count=4`、`result_validation_blocker_recorded=true`、`validation_decision=pending`、`production_compositing_validation_recorded=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`。这不是 completed human review、actual production compositing validation、runtime Data Channel receipt、visible Niagara 或 final toon quality。

## 市面模式到本地 gate 的压缩映射

| 市面成熟模式 | 代表证据 | 本地可复现 gate | 当前证据 | 下一步 |
| --- | --- | --- | --- | --- |
| 完整样本工程的 master edit | A-COM Animation Sample | `episode_master_edit_sandbox`、`mrg_render_manifest_callback` | S2 已创建 `LS_EpisodePreview` 与 3 个 shot；S12 已证明 MRG/MRQ manifest surface；S16 已记录 PIE executor no-output；S17/S19/S23 已通过 command-line executor 输出非黑 PNG/hash；S24 已登记 beauty/debug proxy split manifest；S33 已登记 S31/S32 playback render-budget manifest；S34 已输出 fresh UE/MRQ beauty/debug layer PNG/hash；S35 已登记 MRQ executor callback manifest over S34 layers；S36 已登记 NDC impact-frame reuse manifest over S18 payloads and S35/S34 layer hashes；S37/S38/S39/S40/S41/S42/S43/S44/S58 已登记 NDC runtime blocker、diagnostics、layout/reference configured-no-writer blocker、asset-internals handler-surface diagnostics、handler/context no-handler-acquired diagnostics、source-route map、helper source、direct BuildPlugin toolchain blocker 与 no-retry toolchain inventory blocker；S45 已登记 Movie Graph Execute Script node + Python callback class + queue-job graph preset binding readiness；S46 已登记 Movie Graph callback receipt/output-hash probe；S47 已登记 governed beauty/debug callback/output-hash probe；S48 已登记 single-graph multi-layer topology/no-render probe；S49 已登记 single-graph callback receipt/output-hash probe；S50 已登记 production compositing semantics/no-composite-render probe；S51 已登记 outside-Unreal reference composite PNG/hash probe；S52 已登记 outside-Unreal review packet/contact-sheet PNG/hash probe；S53 已登记 outside-Unreal quality criteria manifest；S54 已登记 outside-Unreal pending human-review manifest；S55 已登记 outside-Unreal human-review request package；S56 已登记 outside-Unreal blank result-intake template；S57 已登记 outside-Unreal result-validation blocker；S59 已登记 UE-internal compositing blocker snapshot；S60/S61/S62 已登记 executor source、live preflight 与 target graph topology readiness；S63 已登记 UE-internal composite execution/output-hash evidence；S64 已登记 post-output production-validation blocker | 执行 human art-direction review result、production compositing validation over S63/S64 output evidence，或先解决 toolchain 后编译/暴露 C++ helper 并执行 Data Channel runtime write/receipt + impact-frame render |
| 2D + Niagara 混合 FX | A-COM、Odyssey、Niagara Examples | `image_plate_2d_fx_layer`、`hybrid_2d_niagara_fx_stack` | S13 已创建 project-owned debug material + UE basic plane proxy，并绑定 `fx_manga_focus_burst_v1` 到 `shot_010` 的 `18-42` 帧；S19 已把 `fx_manga_focus_burst_v1` 与 `fx_sword_slash_arc_v1` 两张 debug card 一起输出非黑 MRQ PNG/hash；S20-S36 已把 project-owned source PNG/hash、UE Texture2D/material binding、texture-backed card MRQ、proxy split、planned flipbook tile policy、generated atlas source PNG/hash、UE atlas material binding、静态 atlas-card MRQ、frame-index material graph setup、离散 FrameIndex state-delta MRQ、runtime time-driven atlas playback MRQ、Sequencer material parameter MRQ、playback render-budget manifest、UE/MRQ layer output、MRQ executor callback manifest 和 NDC impact-frame reuse manifest 串起来 | 从 S36 reuse manifest 升级到 runtime Data Channel write/receipt 或 true MRG AOV/callback execution |
| 重 FX 可重复回放 | Niagara Sim Cache 文档、本机 S9 | `niagara_sim_cache_build` | S9 editor/D3D12 对 template-derived asset 得到 `max_cache_frame_count=1` | project-owned visible Niagara 之后做 multi-frame deterministic cache |
| 非 hero 烟火降本 | Flipbook Baker、Niagara Fluids | `niagara_flipbook_bake` | 本机 API/capture 请求已到 Baker static mesh capture gate，但还未证明可用 texture/mesh 内容 | 先对 authored simple emitter 做 bake，记录 tile/fps/source hash |
| 大量小特效 | Lightweight Emitters | `lightweight_emitter_apply` | 本机已能创建 stateless/lightweight asset shell | 写入简单 sparks/embers/speed-line renderer，验证 100-count preview 成本 |
| 高频命中/脚步事件 | Niagara Examples Pack + Data Channels | `niagara_data_channel_bridge` | S18 已创建/加载 `NDC_ToonImpact` listener asset，生成 20 个 `ndc_toon_impact_v1` payload，并写出 `LS_Shot_020_Impact` binding manifest；S36 已把 20 个 payload 映射到 S35/S34 existing beauty/debug frame hashes；runtime write/receipt 未实测 | 驱动 runtime payload writes，记录 listener receipt counter，再渲染真实 impact frame |
| NDC runtime write/read blocker | UE5.8 Niagara Data Channel Python runtime surface | `ndc_runtime_write_receipt_probe` | S37 已确认 `NiagaraDataChannelSearchParameters`、`NDCAccessContextInst`、`write_to_niagara_data_channel`、`read_from_niagara_data_channel`、`get_data_channel_element_count` 与 writer/reader methods 可见；实际 write attempt 返回 `None`，read count 为 `0`，receipt 仍为 false | 转向 S41 后的 non-legacy runtime path、Blueprint/C++ helper 或 engine-side handler acquisition route，让 writer 创建成功，再用 read count/payload validation 升级 receipt |
| NDC runtime context diagnostics | UE5.8 NDC method/context/asset probes | `ndc_runtime_context_diagnostics_probe` | S38 已记录 6 个 method diagnostics、3 个 struct diagnostics、12 个 asset property probes；`layout_signal_count=0`，且未尝试 runtime payload write、未生成 receipt 或 frame | 转向 S41 后的 non-legacy runtime path、Blueprint/C++ helper 或 engine-side handler acquisition route，让后续 writer 返回有效 writer，再证明 positive read count 或 payload validation |
| NDC runtime layout/reference blocker | UE5.8 NDC reference/search context assignment | `ndc_runtime_layout_reference_probe` | S39 已成功设置 reference/search context，`layout_reference_configured=true`，但 zero-count writer allocation 仍 `runtime_writer_created=false`；未写 payload、未读 Data Channel、未生成 receipt 或 frame | S41 已证明当前 tested handler context path 未取得 handler，下一步改走 non-legacy runtime path、Blueprint/C++ helper 或 engine-side handler acquisition route |
| NDC runtime asset-internals diagnostics | UE5.8 NDC handler/data-channel Python surface | `ndc_runtime_asset_internals_probe` | S40 已记录 9 个 NDC symbol scans、8 个 class probes、20 个 asset property probes、20 个 asset member probes；`NiagaraDataChannelHandler` class surface 可见且 exposes reader/writer method names，但 class abstract，`data_channel_internal_object_detected=false`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0` | S41 已测试当前 Python world/subsystem/asset context path 但未取得 handler；下一步切换 non-legacy runtime path 或 Blueprint/C++ helper |
| NDC runtime handler/context diagnostics | UE5.8 NDC handler acquisition path | `ndc_runtime_handler_context_probe` | S41 已记录 2 个 world-context attempts 与 18 个 handler acquisition attempts；`handler_acquired=false`、`zero_count_writer_attempted=false`、`runtime_writer_created=false`、`runtime_payload_write_attempted=false`、`runtime_data_channel_receipt=false`、`frames_rendered=0` | 需要 non-legacy runtime path、Blueprint/C++ helper 或 engine-side handler acquisition route；writer 创建成功后才能进入 payload write/read-count gate |
| NDC runtime source-route map | UE5.8 Niagara source raw-channel route | `ndc_runtime_source_route_map` | S42 已扫描 NiagaraDataChannelFunctionLibrary header/cpp、PCG Niagara interop sample 与 WaterAdvanced sample；`recommended_route_id=cpp_raw_channel_create_writer`、`raw_channel_create_writer_detected=true`、`asset_get_route_detected=true`、`pcg_sample_detected=true`，且 runtime/write/render flags 仍为 false | S43 已把 helper source 落到 project plugin；后续必须先编译/暴露 helper，writer 成功后才进入 payload write/read-count gate |
| NDC runtime C++ helper source | `AmaraToonNiagaraAuthoring` project plugin source | `ndc_runtime_cpp_helper_source` | S43 已在 helper source 中记录 `ProbeNdcRawChannelWriterRouteJson`、`Channel->Get()`、`UNiagaraDataChannelLibrary::CreateDataChannelWriter` 与 positive Count guard；`compiled_helper_available=false`、`python_function_available=false`、`runtime_data_channel_receipt=false` | 解决 UE 5.8 C++ toolchain blocker，启用/编译 plugin，再从 Unreal Python/Blueprint 调用 helper 进入 positive Count writer/receipt gate |
| NDC runtime C++ helper BuildPlugin gate | UE5.8 UAT/UBT direct plugin build | `ndc_runtime_cpp_helper_build` | S44 已直接执行 `RunUAT BuildPlugin` 构建 `AmaraToonNiagaraAuthoring`；`build_attempted=true`、`build_succeeded=false`、`build_exit_code=6`、`ubt_invoked=true`、`toolchain_blocker_detected=true`、`banned_msvc_range_detected=true`、`helper_compile_reached=false`、`compiled_helper_available=false` | 安装或指向 MSVC `14.50.35717`/合规 clang-cl 后重跑 BuildPlugin；只有 helper compile 和 Python/Blueprint exposure 成功后才能进入 positive Count writer/receipt gate |
| NDC runtime C++ toolchain inventory gate | Local MSVC/`clang-cl` inventory after S44 | `ndc_runtime_cpp_toolchain_inventory` | S58 已读取 S44 blocker 并记录 `installed_msvc_version_count=2`、`banned_msvc_version_count=1`、`supported_msvc_version_found=false`、`required_toolchain_hint=14.50.35717`、`clang_cl_found=false`、`build_attempted=false`、`compiled_helper_available=false` | 先安装或指向 MSVC `14.50.35717`/合规 `clang-cl`，再重跑 S44；S58 本身不代表 BuildPlugin retry 或 helper compilation |
| Movie Graph Execute Script callback readiness | UE5.8 Movie Render Graph + Python callback class | `mrg_callback_execution_probe` | S45 已创建 Movie Graph config asset、`MovieGraphExecuteScriptNode`、Python `MovieGraphScriptBase` callback class binding 和 queue-job graph preset binding；`render_requested=false`、`movie_graph_callback_executed=false`、`callback_record_count=0`、`frames_rendered=0`、`mrg_aov_output=false` | S46/S47/S49 已取得 callback receipt records 与 output hashes，S50 已补 semantics，S51 已补 outside-Unreal reference composite output，S52/S53/S54/S55/S56/S57 已补 review packet、criteria manifest、pending slot manifest、request package、blank result-intake template 与 validation blocker，S59 已补 UE-internal compositing blocker snapshot，S60/S61/S62/S63/S64 已补 executor source、live preflight、target graph topology、UE-internal composite output-hash 与 post-output blocker evidence；后续必须用 completed human review result、source gate ids、frame range、output path/hash 和 production compositing validation evidence 证明生产级 MRG compositing quality 后才能升级 claim |
| Movie Graph queue execution attempt | UE5.8 Movie Render Graph + command-line Python host executor | `mrg_queue_execution_probe` | S46 已通过 `AmaraToonS46MovieGraphQueueExecutor` 完成一次 Movie Graph queue execution；`pipeline_class=MovieGraphPipeline`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_record_count=4`、`frames_rendered=2`、`output_hash_count=2`、`unique_output_hash_count=1`、`mrg_aov_output=true` | S47 已扩展为 governed beauty/debug output，S48 已扩展为 single-graph topology，S49 已扩展为 single-graph callback/output-hash evidence，S50 已扩展为 semantics manifest，S51 已扩展为 outside-Unreal reference composite output，S52/S53/S54/S55/S56/S57 已扩展为 review packet、criteria manifest、pending slot manifest、request package、blank result-intake template 与 validation blocker，S59 已扩展为 UE-internal compositing validation blocker snapshot，S63 已扩展为 UE-internal composite execution/output-hash evidence；仍需 completed human review result 与 production compositing validation |
| Movie Graph beauty/debug output probe | UE5.8 Movie Render Graph + command-line Python host executor | `mrg_beauty_debug_output_probe` | S47 已通过 `AmaraToonS47MovieGraphBeautyDebugExecutor` 完成 governed beauty/debug two-job Movie Graph output probe；`pipeline_class=MovieGraphPipeline`、`callback_record_count=8`、`frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`governed_beauty_debug_output=true`、`mrg_aov_output=true`；S48 已取得 single-graph topology/no-render evidence；S49 已取得 single-graph callback/output-hash evidence | 仍需 production compositing validation；Data Channel receipt、visible Niagara 和 final toon quality 仍要分开验证 |
| 动作 timing 输入 | Game Animation Sample 或 clean-room action clip | `anim_event_fx_bridge` | 当前 plan 用手写 frame timing，没有动作/notify 来源 | 私有导入或自建 1 段挥砍动作，输出 socket/notify-to-FX manifest |
| 高质量体积烟云 | SVT/VDB、Houdini Project GROT | `volume_fx_import` | 本机 API surface 可见，但没有资产/渲染成本证据 | 仅在 MRQ manifest 与 cache gate 稳定后做 Phase 2 spike |

## 落地优先级评分

评分只服务 `amara_local` 下一步工程，不评价美术上限。

| Rank | 方案 | 证据强度 | 一人可落地 | License 风险 | 本机未知数 | 决策 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | MRG/MRQ render manifest callback | A | 高 | 低 | 中：S12 已证明 surface，S16 已证明 request/callback no-output，S17/S19/S23 已证明 command-line nonblack PNG/hash，S24 已证明 proxy split manifest，S25 已证明 planned flipbook tile policy manifest，S26 已证明 generated atlas source PNG/hash，S27 已证明 UE atlas material binding，S28 已证明静态 atlas-card MRQ hash，S29 已证明 frame-index material graph setup，S30 已证明离散 FrameIndex state-delta MRQ hash，S31 已证明单个 MRQ job runtime time-driven atlas playback hash，S32 已证明 Sequencer material parameter MRQ hash，S33 已证明 S31/S32 playback render-budget manifest，S34 已证明 fresh UE/MRQ beauty/debug layer output，S35 已证明 MRQ executor callback manifest fallback，S36 已证明 NDC impact-frame reuse manifest over existing layer hashes | `implement_now_true_mrg_or_data_channel` |
| 2 | Image Plate / 2D FX layer | A/B | 高 | 低到中 | 低：S13 已证明 debug proxy layer + sequence binding，S19/S23 已证明 2D card 可见 MRQ/hash，S24 已登记 beauty/debug proxy split，S25 已登记 flipbook tile policy，S26 已登记 atlas source hashes，S27 已登记 atlas material bindings，S28 已登记静态 atlas-card MRQ hash，S29 已登记 frame-index material graph setup，S30 已登记离散 FrameIndex state-delta MRQ hash，S31 已登记 runtime playback MRQ hash，S32 已登记 Sequencer parameter MRQ hash，S33 已登记 playback render-budget manifest，S34 已登记 UE/MRQ layer output，S35 已登记 callback manifest fallback，S36 已登记 NDC impact-frame reuse manifest | `implement_now_runtime_data_channel_or_true_mrg` |
| 3 | Niagara Data Channel impact listener | A | 高 | 低 | 中：S18 listener asset/report 与 S36 payload-to-frame reuse manifest 已有，runtime write/receipt 未实测 | `implement_now_extend_runtime_receipt` |
| 4 | Sim Cache for authored Niagara | A | 中 | 低 | 中高：project-owned visible system 未完成 | `blocked_by_S11_then_implement` |
| 5 | Flipbook Baker for smoke/fire/mist | A | 中 | 低 | 中：Baker 请求可达，输出内容未验 | `implement_after_visible_fx` |
| 6 | Lightweight Emitters | A | 中 | 低 | 中：asset shell 已有，renderer 未写入 | `implement_after_S13` |
| 7 | A-COM private dissection | A | 中 | 中 | 低：是私有导入/拆解任务 | `adopt_private` |
| 8 | Niagara Examples Pack private baseline | A | 中 | 中 | 低：官方样例，但内容需隔离 | `adopt_private` |
| 9 | Game Animation Sample timing base | A | 中 | 中 | 中：需要动作资产隔离 | `adopt_private_or_clean_room` |
| 10 | SVT/VDB/Houdini volume FX | A/B | 低到中 | 中高 | 高：成本/材质/MRQ 未验 | `phase2_spike` |
| 11 | Substrate toon material | A | 中 | 低 | 中：不影响 VFX 闭环 | `phase2_spike` |
| 12 | Commercial stylized VFX packs | B | 高 | 中高 | 中：质量/参数可抽象性未知 | `benchmark_only` |

## 推荐的 S13-S17 切片

### S13 `image_plate_2d_fx_probe`

目标：证明动漫常见的平面爆闪、集中线、刀光 smear 可以作为 project-owned 2D layer 进入同一 shot manifest。

当前状态：已通过。`ue_image_plate_2d_fx.latest.json` 记录 `project_owned_2d_layer_sequence_bound`，但 `frames_rendered=0`，因此不能升级为 MRQ 成片或最终合成质量证据。

最小验收：

- 在 `/Game/Amara/Toon/Preview/` 创建或加载一个 2D FX preview level。
- 使用 project-owned texture/material/plane 或 Image Plate 代理，不依赖 Odyssey。
- 将 `fx_manga_focus_burst_v1` 或 `fx_sword_slash_arc_v1` 的一个 layer 绑定到 `shot_010` 或 `shot_020`。
- 输出 `ue_image_plate_2d_fx.latest.json`：sequence、frame range、camera binding、layer asset path、source/license、debug output policy。

### S14 `acom_private_dissection_report`

目标：把 A-COM 当作私有工程拓扑样本，不复制资产。

最小验收：

- 私有路径导入 A-COM，不把 `.uasset` 提交到公开 repo。
- 输出拓扑摘要：Master Level、Master Edit、shot sequence、FX layer 命名、Niagara/Image Plate 分层、render preset。
- 把可复用 pattern 映射为 project-owned naming convention，而不是引用 A-COM asset path。

### S15 `project_owned_visible_niagara`

目标：解除 S11 后，让 project-owned NiagaraSystem 真正包含 emitter handle，并能在 editor/D3D12 下可见/可 cache。

最小验收：

- 安装或切换 UE 5.8 支持的 C++ toolchain。
- 编译并启用 `AmaraToonNiagaraAuthoring`。
- 运行 S11 wrapper probe，证据从 `wrapper_build_blocked` 升级到 `project_owned_system_with_emitter`。
- 创建最小可见 CPU emitter：sprite/ribbon/mesh 任一可见 renderer，绑定 `fx_sword_slash_arc_v1` 参数。

### S16 `mrq_preview_render_hash`

目标：把当前研究包从“manifest surface”推进到“有可复验输出帧”。

当前状态：已跑到 blocker。`ue_mrq_preview_render_hash.latest.json` 记录 `mrq_render_requested_no_completion`：render level、proxy actor、camera cut、MRQ job、PNG output setting 与 `MoviePipelinePIEExecutor` request 都已创建/请求，executor callback 也写回 report；但输出目录只有 manifest JSON，没有 PNG/hash。UE log 仍显示 MRQ 在 `[0,1000)` camera range 上初始化后遇到 `PIE Ended while Movie Pipeline was still active`，并 flush 0 image tasks。

### S17 `mrq_commandline_preview_hash`

目标：把 S16 的 no-output blocker 分离成 executor 生命周期问题与画面可见性问题。

当前状态：已通过 command-line output/hash + nonblack visibility gate。`ue_mrq_commandline_preview_hash.latest.json` 记录 `mrq_commandline_preview_render_hashes`，输出 1 张 `640x360` PNG，SHA-256 为 `10c5db30edf82601ef68176995728eed0a70d6091c2aa850b696155e9343e7c1`。Decoded pixel analysis 显示 `non_black_pixels=11040`、`unique_color_count=35`、`visual_evidence_level=nonblack_render_frame`。Runtime diagnostics 记录 map 中存在 S16 proxy/camera，且 camera rotation 已修正为 `pitch=-90`。所以 S17 证明 MRQ command-line 闭环和 S13 debug 2D FX 可见输出，不证明最终 toon 合成质量或 project-owned Niagara 可见。

后续验收：

- 增加 render budget、elapsed time、beauty/debug-layer split 和 frame-range manifest。
- 用 project-owned texture/flipbook 替代当前 debug material。
- 复用该 gate 到 `fx_sword_slash_arc_v1` 和 Data Channel impact listener 后再扩张 hero Niagara。

最小验收：

- 使用 `LS_EpisodePreview` 或单 shot LevelSequence。
- MRQ/MRG 输出至少 beauty PNG 与 manifest JSON。
- manifest 记录 `trace_id`、styleboard、shot ids、primitive ids、output path、hash、render authority。
- 若没有可见 project-owned Niagara，render 必须标记为 `ue_preview_without_visible_project_owned_fx`，避免误写。

### S19 `two_card_fx_library_probe`

目标：证明 S17 的 command-line MRQ/hash gate 可以复用到两个 project-owned 2D card primitive，而不是只服务单张 debug layer。

当前状态：已通过 two-card nonblack visibility gate。`ue_two_card_fx_library.latest.json` 记录 `two_card_nonblack_render_frame`，输出 1 张 `640x360` PNG，SHA-256 为 `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`。Decoded pixel analysis 显示 `non_black_pixels=78575`、`unique_color_count=607`、`cyan_focus=57104`、`magenta_slash=21471`。Setup 记录两张 project-owned debug material/card、`LS_S19_TwoCardFXLibraryProbe` camera cut 和 `op_slash_arc` primitive fallback。调试中已确认空 transform track 会覆盖 card transform，因此 S19 sequence 采用重建 asset + possessable binding + camera cut。

后续验收：

- S23 已完成 texture-backed material instance 版；S24 已把 S23/S19 output hashes 登记成 beauty/debug proxy split；S25 已把 S20/S23/S24 evidence 登记成 planned flipbook tile policy；S26 已把 S25 policy 生成 project-owned atlas source PNG/hash；S27 已把 atlas source 导入 UE Texture2D 并绑定 flipbook material instance 参数；S28 已把 atlas material instances 应用到静态 2D cards 并输出非黑 MRQ PNG/hash；S29 已补 frame-index atlas material graph/parameter setup；S30 已补两个离散 `FrameIndex` state-delta MRQ PNG/hash；S31 已补单个 MRQ job runtime time-driven atlas playback PNG/hash；S32 已补 Sequencer material parameter MRQ PNG/hash；S33 已补 S31/S32 playback render-budget manifest；S34 已补 fresh UE/MRQ beauty/debug layer PNG/hash；S35 已补 MRQ executor callback manifest over S34 layer outputs；S36 已补 NDC impact-frame reuse manifest over S18 payloads and S35/S34 layer outputs。
- 升级到 true Movie Render Graph callback/AOV execution，或先验证 NDC abstract handler surface / non-legacy runtime path 后执行 runtime Data Channel write/receipt + impact-frame render，并在 manifest 记录 render time、frame count、hash、visible color/alpha regions。
- 把 S36 reuse manifest 升级为真实 Data Channel impact frame，而不是只复用 existing layer hashes。
- 把同样的 gate 迁移到 Data Channel impact listener 或 authored visible Niagara 后再声称 VFX 系统可见。

### S23 `texture_card_mrq`

目标：证明 S22 的 UE Texture2D/material instance binding 能落回两张 2D card，并复用 S17/S19 的 command-line MRQ/hash gate。

当前状态：已通过 texture-backed two-card nonblack visibility gate。`ue_texture_card_mrq.latest.json` 记录 `texture_card_nonblack_render_frame`，输出 1 张 `640x360` PNG，SHA-256 为 `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`。Decoded pixel analysis 显示 `non_black_pixels=28348`、`unique_color_count=10039`，并记录可见 `cyan_focus` 与 `magenta_slash` regions。Setup 记录 `LV_TextureCardMRQProbe`、`LS_S23_TextureCardMRQProbe`、两张 texture-backed card、两个 S22 material instance path，以及 `S23_texture_card_render_budget_manifest`。

后续验收：

- 增加 beauty/debug render-layer separation，避免把 debug visibility gate 写成 final compositing。
- S25 已把静态 texture source 扩展为 flipbook tile policy，并记录 tile、fps 与 source hash；S26 已补 generated atlas source PNG/hash；S27 已补 UE atlas Texture2D import/material parameter binding；S28 已补静态 atlas-card MRQ PNG/hash；S29 已补 frame-index atlas material graph/parameter setup；S30 已补两个离散 `FrameIndex` state-delta MRQ PNG/hash；S31 已补 runtime time-driven atlas playback MRQ PNG/hash；S32 已补 Sequencer material parameter MRQ PNG/hash；S33 已补 S31/S32 playback render-budget manifest；S34 已补 fresh UE/MRQ beauty/debug layer PNG/hash；S35 已补 MRQ executor callback manifest over S34 layers；S36 已补 Data Channel impact-frame reuse manifest；S37/S38/S39/S40/S41/S42/S43/S44/S58 已补 runtime blocker、diagnostics、layout/reference configured-no-writer blocker、asset-internals handler-surface diagnostics、handler/context no-handler-acquired diagnostics、source-route map、helper source、direct BuildPlugin toolchain blocker 与 no-retry toolchain inventory blocker；S45 已补 Movie Graph graph-bound readiness；S46 已补 callback receipt/output-hash probe；下一步扩展为 governed beauty/debug 或 multi-layer production AOV output，或解决 C++ toolchain 后做 runtime Data Channel write/receipt + impact-frame render。
- 把 S36 reuse manifest 升级到 runtime Data Channel receipt / authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S24 `texture_card_layer_split`

目标：在真正 MRQ/MRG render-layer 或 AOV 输出前，先把 S23 texture-backed frame 和 S19 debug-card frame 登记成可审计 beauty/debug proxy split manifest。

当前状态：已通过 outside-Unreal proxy split gate。`ue_texture_card_layer_split.latest.json` 记录 `beauty_debug_proxy_split_manifest`，`beauty_proxy` 复用 S23 PNG/hash `4ade456a3f97c472708ab11a165e5ecb889f7694f23b610a29da50c0f4949747`，`debug_proxy` 复用 S19 PNG/hash `d00e67734fa3792c78abfeff05a09d7a7dd74b7bfe0b877b24877008fbfc3cda`，并明确 `new_frames_rendered=0`。

后续验收：

- S34 已完成 true UE/MRQ beauty/debug layer output，S35 已完成 MRQ executor callback manifest fallback，S36 已完成 Data Channel impact-frame reuse manifest，S37 已完成 runtime write/read surface blocker probe，S38 已完成 method/context/asset-layout diagnostics，S39 已完成 layout/reference/search context configured-no-writer blocker，S40 已完成 asset-internals handler-surface diagnostics，S41 已完成 handler/context no-handler-acquired diagnostics，S42 已完成 source-backed raw-channel route map，S43 已完成 helper source/toolchain-blocked gate，S44 已完成 direct BuildPlugin toolchain-blocked gate，S45 已完成 graph-bound readiness，S46 已完成 callback receipt/output-hash probe；下一步必须扩展为 governed beauty/debug 或 multi-layer production AOV output 后才能升级到生产级 Movie Render Graph callback/AOV execution，或解决 toolchain 后再做 runtime receipt + impact-frame render。
- 用 S25 后续的 generated flipbook atlas/playback 重复该 split，而不是只复用静态 texture-card output。
- 完成 runtime Data Channel receipt 和真实 impact-frame render 后再升级动作 VFX 可见性 claim。

### S25 `flipbook_tile_policy`

目标：在生成真正 flipbook atlas 或 UE material playback 前，先把 S20 source PNG/hash 与 S23/S24 render/proxy evidence 映射成可审计 tile/fps/frame-count policy。

当前状态：已通过 outside-Unreal flipbook policy gate。`ue_flipbook_tile_policy.latest.json` 记录 `flipbook_tile_policy_manifest`，两个 primitive 均使用 `4x4` tile grid、`128x128` tile size 与 `12` fps；`fx_manga_focus_burst_v1` planned frame count 为 `8`，`fx_sword_slash_arc_v1` planned frame count 为 `6`；`generated_atlas_count=0`、`playback_verified=false`、`new_frames_rendered=0`。

后续验收：

- 生成 project-owned atlas texture，并记录 atlas hash、tile source mapping 和 rollback。
- 在 UE material instance 中绑定 atlas playback 参数，并用 MRQ 输出 PNG/hash。
- 用 generated playback frame 更新 S24-style beauty/debug split，而不是只登记 planned policy。

### S26 `flipbook_atlas_source`

目标：在 UE import/material playback 前，先把 S25 planned tile policy 变成可校验的 project-owned atlas source PNG/hash。

当前状态：已通过 outside-Unreal atlas source gate。[ue_flipbook_atlas_source.latest.json](ue_flipbook_atlas_source.latest.json) 记录 `flipbook_atlas_source_png_hashes`，两张 atlas 都是 `512x512`、`4x4` tiles、`128x128` tile size 与 `12` fps；focus atlas SHA-256 为 `04793930ae68bbb7307132397055dd4cc000b3b9c3ff67e1fe7104d192d3f4fe`，sword slash atlas SHA-256 为 `c557f9ad3a7bc761de6135078c12e3579c50cec4d511be7c7c814bc9fd908b7b`；`generated_atlas_count=2`、`ue_imported=false`、`playback_verified=false`、`baker_output=false`、`mrq_frames_rendered=0`。

后续验收：

- 将 S26 atlas PNG 导入 UE Texture2D，并记录 atlas asset path、source hash 与 rollback。
- 在 material instance 中绑定 atlas playback 参数，明确 frame count/fps/tile layout。
- 使用 command-line MRQ 输出 playback frame/hash，并用 S34-style MRQ layer output、S35-style callback manifest 或 true MRG AOV manifest 记录 beauty/debug。

### S27 `flipbook_atlas_material_import`

目标：把 S26 atlas source PNG/hash 升级为 UE Texture2D import 和 material parameter binding evidence，但不把它写成 playback 或 render evidence。

当前状态：已通过 UE atlas material import gate。[ue_flipbook_atlas_material_import.latest.json](ue_flipbook_atlas_material_import.latest.json) 记录 `ue_flipbook_atlas_texture_material_binding_assets`，两张 atlas 均导入/加载为 Texture2D，`texture_imports_created=2`、`materials_bound_in_ue=2`、`atlas_parameter_binding_count=2`；material instances 绑定 `FlipbookTexture`、`FlipbookColumns`、`FlipbookRows`、`FlipbookFrameCount`、`FlipbookFPS`；`playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`。

后续验收：

- 在 material graph 或 Sequencer 中驱动 frame index/time，并验证 flipbook playback。
- 使用 command-line MRQ 输出两个或更多 frame-index 状态，并用 hash 或 pixel delta 验证 playback。
- 将 playback output 接入 S34-style MRQ layer output、S35-style callback manifest 或 true MRG AOV manifest，而不是只登记静态 material binding。

### S28 `flipbook_atlas_card_mrq`

目标：把 S27 atlas material binding 升级为静态 atlas-backed 2D card command-line MRQ PNG/hash evidence，但不把它写成 frame-index playback、render-layer/AOV 或 final-quality evidence。

当前状态：已通过静态 atlas-card MRQ gate。[ue_flipbook_atlas_card_mrq.latest.json](ue_flipbook_atlas_card_mrq.latest.json) 记录 `flipbook_atlas_card_nonblack_render_frame`，输出 1 张 `640x360` PNG，SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca`；decoded pixel analysis 显示 `non_black_pixels=24541`、`unique_color_count=9740`，并记录可见 `cyan_focus` 与 `magenta_slash`；`playback_verified=false`、`frame_index_driven=false`。

后续验收：

- 在 material graph 或 Sequencer 中驱动 frame index/time，并验证 flipbook playback。
- 将 S28 output 接入 S34-style MRQ layer output、S35-style callback manifest 或 true MRG AOV manifest，而不是只登记静态 card visibility。
- 复用该 gate 到 Data Channel impact-frame 或 authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S29 `flipbook_atlas_frame_index_material`

目标：把 S27/S28 atlas evidence 升级为 UE material graph/parameter setup for `FrameIndex` atlas sampling，但不把它写成 playback、render output、render-layer/AOV 或 final-quality evidence。
当前状态：已通过 frame-index material graph setup gate。[ue_flipbook_atlas_frame_index_material.latest.json](ue_flipbook_atlas_frame_index_material.latest.json) 记录 `ue_flipbook_atlas_frame_index_material_graph_bound`，两套 `*_FrameIndex` parent material/material instance 均存在，`frame_index_material_count=2`、`frame_index_graph_bound_count=2`、`frame_index_parameter_binding_count=2`；`playback_verified=false`、`frames_rendered=0`、`mrq_frames_rendered=0`。
后续验收：
- S30 已通过 command-line MRQ 输出两个离散 frame-index 状态；S31 已通过 runtime material time node 在单个 MRQ job 中输出 frame-index estimate `0` 与 `1` 的 playback frames；S32 已用 Sequencer material parameter tracks 显式驱动 `FrameIndex` 并验证 0/1 keyframe playback；S33 已把 S31/S32 playback evidence 汇总为 render-budget manifest。
- 用 output hash 或 pixel delta 验证 continuous frame-index sampling 真的改变画面，再声明 Sequencer/runtime-driven animation。
- 将 verified playback output 接入 S34-style MRQ layer output、S35-style callback manifest 或 true MRG AOV manifest，而不是只登记 material graph setup。

### S30 `flipbook_atlas_frame_index_state_mrq`

目标：把 S29 frame-index material graph setup 升级为两个离散 `FrameIndex` 状态的 command-line MRQ PNG/hash/pixel delta evidence，但不把它写成 continuous Sequencer-driven animation、render-layer/AOV 或 final-quality evidence。

当前状态：已通过 discrete state-delta MRQ gate。[ue_flipbook_atlas_frame_index_state_mrq.latest.json](ue_flipbook_atlas_frame_index_state_mrq.latest.json) 记录 `flipbook_atlas_frame_index_state_delta_mrq_frames`，输出两个 `640x360` PNG，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`；`frames_rendered=2`、`unique_output_hash_count=2`、`frame_index_state_delta_verified=true`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`sequencer_animation_verified=false`、`render_layer_aov_output=false`。

后续验收：

- 将离散 executor-driven state delta 升级为 Sequencer 或 runtime parameter collection 驱动的 continuous playback。
- S34 已把 S30/S31/S32 output 与 S33 budget manifest 推进到 MRQ layer output，S35 已登记 MRQ executor callback manifest，S36 已登记 NDC impact-frame reuse manifest，S45/S46/S47/S48/S49/S50/S51/S52/S53/S54/S55/S56/S57/S59/S60/S61/S62/S63/S64 已把 Movie Graph 路径推进到 graph-bound、callback receipt/output-hash、governed beauty/debug output、single-graph topology/no-render、single-graph execution/output-hash、production compositing semantics/no-composite-render、outside-Unreal reference composite output、review packet probe、quality criteria manifest、pending human-review slot manifest、request package、blank result-intake template、result-validation blocker、UE-internal compositing blocker snapshot、source/preflight/topology readiness、UE-internal composite output hashes 与 post-output production-validation blocker；下一步执行 completed human art-direction review result、production compositing validation over S63/S64 output evidence，或先解决 S58 toolchain blocker 后接入 runtime Data Channel receipt/render，而不是只登记 state-delta/runtime/Sequencer playback MRQ。
- 完成 runtime Data Channel receipt / authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S31 `flipbook_atlas_runtime_playback_mrq`

目标：把 S30 离散 state-delta MRQ 升级为单个 command-line MRQ job 中的 runtime time-driven atlas playback PNG/hash/frame-index estimate evidence，但不把它写成 Sequencer-driven material parameter animation、render-layer/AOV 或 final-quality evidence。

当前状态：已通过 runtime playback MRQ gate。[ue_flipbook_atlas_runtime_playback_mrq.latest.json](ue_flipbook_atlas_runtime_playback_mrq.latest.json) 记录 `flipbook_atlas_runtime_frame_index_playback_mrq_frames`，输出两个 `640x360` PNG，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；`frames_rendered=2`、`mrq_frames_rendered=2`、`unique_output_hash_count=2`、`runtime_playback_verified=true`、`single_mrq_job_verified=true`、`frame_index_values=[0,1]`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`sequencer_animation_verified=false`、`render_layer_aov_output=false`。

后续验收：

- S32 已把 runtime material time-node playback 升级为 Sequencer material parameter tracks 显式驱动的 `FrameIndex` animation evidence。
- S34 已把 S31/S32 output 与 S33 budget manifest 推进到 MRQ layer output，S35 已登记 MRQ executor callback manifest，S36 已登记 NDC impact-frame reuse manifest，S45/S46/S47/S48/S49/S50/S51/S52/S53/S54/S55/S56/S57/S59/S60/S61/S62/S63/S64 已把 Movie Graph 路径推进到 graph-bound、callback receipt/output-hash、governed beauty/debug output、single-graph topology/no-render、single-graph execution/output-hash、production compositing semantics/no-composite-render、outside-Unreal reference composite output、review packet probe、quality criteria manifest、pending human-review slot manifest、request package、blank result-intake template、result-validation blocker、UE-internal compositing blocker snapshot、source/preflight/topology readiness、UE-internal composite output hashes 与 post-output production-validation blocker；下一步执行 completed human art-direction review result、production compositing validation over S63/S64 output evidence，或先解决 S58 toolchain blocker 后接入 runtime Data Channel receipt/render，而不是只登记 runtime/Sequencer playback MRQ。
- 完成 runtime Data Channel receipt / authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S32 `flipbook_atlas_sequencer_parameter_mrq`

目标：把 S31 runtime time-node playback 升级为 Sequencer material parameter tracks 显式驱动 `FrameIndex` 的 command-line MRQ PNG/hash/frame-index estimate evidence，但不把它写成 render-layer/AOV、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 Sequencer parameter MRQ gate。[ue_flipbook_atlas_sequencer_parameter_mrq.latest.json](ue_flipbook_atlas_sequencer_parameter_mrq.latest.json) 记录 `flipbook_atlas_sequencer_parameter_mrq_frames`，输出两个 `640x360` PNG，SHA-256 分别为 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；`frames_rendered=2`、`mrq_frames_rendered=2`、`unique_output_hash_count=2`、`sequencer_animation_verified=true`、`material_parameter_keyframes_verified=true`、`single_mrq_job_verified=true`、`frame_index_values=[0,1]`，两帧均 decoded nonblack 且可见 `cyan_focus` 与 `magenta_slash`；`runtime_data_channel_receipt=false`、`visible_niagara=false`、`render_layer_aov_output=false`。

后续验收：

- S34 已把 S31/S32 output 与 S33 budget manifest 推进到 MRQ layer output，S35 已登记 MRQ executor callback manifest，S36 已登记 NDC impact-frame reuse manifest，S45/S46/S47/S48/S49/S50/S51/S52/S53/S54/S55/S56/S57/S59/S60/S61/S62/S63/S64 已把 Movie Graph 路径推进到 graph-bound、callback receipt/output-hash、governed beauty/debug output、single-graph topology/no-render、single-graph execution/output-hash、production compositing semantics/no-composite-render、outside-Unreal reference composite output、review packet probe、quality criteria manifest、pending human-review slot manifest、request package、blank result-intake template、result-validation blocker、UE-internal compositing blocker snapshot、source/preflight/topology readiness、UE-internal composite output hashes 与 post-output production-validation blocker；下一步执行 completed human art-direction review result、production compositing validation over S63/S64 output evidence，或先解决 S58 toolchain blocker 后接入 runtime Data Channel receipt/render，而不是只登记 playback MRQ。
- 完成 runtime Data Channel receipt / authored visible Niagara 后，再升级 VFX 系统可见性 claim。

### S33 `flipbook_atlas_render_budget`

目标：把 S31 runtime playback 与 S32 Sequencer parameter MRQ 的现有 render-budget blocks、output hashes、frame counts 和 byte counts 汇总成可审计 manifest，但不把它写成新渲染、render-layer/AOV、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 outside-Unreal render-budget manifest gate。[ue_flipbook_atlas_render_budget.latest.json](ue_flipbook_atlas_render_budget.latest.json) 记录 `flipbook_atlas_render_budget_manifest`，`source_gate_count=2`、`frames_rendered=4`、`mrq_frames_rendered=4`、`mrq_job_count=2`、`output_hash_count=4`、`unique_output_hash_count=2`、`output_total_bytes=421734`、`elapsed_seconds=1.03`、`average_seconds_per_frame=0.258`、`max_seconds_per_frame=0.271`、`max_bytes_per_frame=105433.5`、`new_frames_rendered=0`。

后续验收：

- S34 已把 S31/S32 playback output 升级到 fresh UE/MRQ beauty/debug layer output，S35 已把该 layer output 登记成 MRQ executor callback manifest，S36 已把 S18 payloads 映射到 existing layer hashes，并让 S33-style budget manifest 覆盖该新 render gate。
- 完成 runtime Data Channel receipt 和真实 impact output 后重复 budget manifest，验证 receipt/render 成本。
- 接入 authored visible Niagara 后重复 budget manifest，避免把 2D card playback budget 外推到 Niagara 成片。

### S34 `flipbook_atlas_layer_aov_mrq`

目标：把 S32/S19 atlas/debug evidence 升级为 fresh UE/MRQ beauty/debug layer sequence output，但不把它写成 MRG AOV callback、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 UE/MRQ layer output gate。[ue_flipbook_atlas_layer_aov_mrq.latest.json](ue_flipbook_atlas_layer_aov_mrq.latest.json) 记录 `flipbook_atlas_true_mrq_layer_outputs`，`layer_count=2`、`frames_rendered=4`、`mrq_frames_rendered=4`、`mrq_job_count=2`、`unique_output_hash_count=3`、`output_total_bytes=418665`、`new_frames_rendered=4`。Beauty layer 输出 SHA-256 `24d494cefb48c6854d2abfc38afcf93a2cce648fe6f185c97d4fde1706e29aca` 与 `0e502e565295f0acf8366bb8f27b21beac15675109cabaf2730603ef828cb2f4`；debug layer 两帧输出相同 SHA-256 `4baf7d75ad38055d9633021bcccc85b96fbe16a105606a0357cc3124365a7c60`。`true_mrq_layer_output=true`、`render_layer_aov_output=true` 只限定为 UE/MRQ layer sequence output；`mrg_aov_output=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- S35 已把 S34 MRQ layer output 归一成 MRQ executor callback manifest，S36 已把 S18 payloads 映射到 existing layer hashes，S45/S46/S47/S48/S49/S50/S51/S52/S53/S54/S55/S56/S57/S59/S60/S61/S62/S63/S64 已把 Movie Graph 路线推进到 graph-bound、callback receipt/output-hash、governed beauty/debug output、single-graph topology/no-render、single-graph execution/output-hash、production compositing semantics/no-composite-render、outside-Unreal reference composite output、review packet probe、quality criteria manifest、pending human-review slot manifest、request package、blank result-intake template、result-validation blocker、UE-internal compositing blocker snapshot、source/preflight/topology readiness、UE-internal composite output hashes 与 post-output production-validation blocker；下一步执行 completed human art-direction review result、production compositing validation over S63/S64 output evidence，或先解决 S58 toolchain blocker 后推进 runtime Data Channel impact render，而不是只用两个 layer sequences、executor callback records、queue attempt、topology、reuse manifest 或 reference artifact 近似。
- 完成真实 Data Channel impact-frame render 后重复 layer output 与 budget manifest。
- 接入 authored visible Niagara 后重复 layer output，避免把 2D card layer evidence 外推到 Niagara 成片。

### S35 `flipbook_atlas_mrg_callback_manifest`

目标：把 S12 Movie Graph callback surface discovery 与 S34 layer output 归一成可审计 MRQ executor callback manifest，但不把它写成 true Movie Render Graph callback execution、MRG AOV output、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 outside-Unreal callback-manifest fallback gate。[ue_flipbook_atlas_mrg_callback_manifest.latest.json](ue_flipbook_atlas_mrg_callback_manifest.latest.json) 记录 `mrq_executor_callback_manifest_over_mrq_layers`，`callback_record_count=2`、`frames_rendered=4`、`mrq_frames_rendered=4`、`mrq_job_count=2`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=418665`、`new_frames_rendered=0`。`mrq_executor_callback_manifest=true`、`movie_graph_callback_executed=false`、`render_layer_aov_output=true`、`mrg_aov_output=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- 在真实 Movie Render Graph callback/Execute Script 路径中生成 job/shot callback records 和 AOV output manifest。
- S36 已把 S18 payloads 映射到 S35/S34 existing layer hashes；下一步执行 runtime Data Channel write/receipt 和真实 impact-frame render，而不是只重复 reuse manifest。
- 接入 authored visible Niagara 后重复 callback manifest，避免把 2D card callback fallback 外推到 Niagara 成片。

### S45 `mrg_callback_execution_probe`

目标：把 S12/S35 的 Movie Graph surface/manifest fallback 推进到真实 Movie Graph config + Execute Script node + Python callback class + queue job graph preset binding，但不请求 render，也不把它写成 callback execution、receipt、MRG AOV、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 graph-bound/no-render readiness gate。[ue_mrg_callback_execution_probe.latest.json](ue_mrg_callback_execution_probe.latest.json) 记录 `mrg_execute_script_node_graph_bound_no_render`，`graph_config_asset_created=true`、`execute_script_node_created=true`、`python_callback_class_registered=true`、`execute_script_node_script_bound=true`、`graph_preset_bound_to_queue_job=true`、`queue_job_created=true`。`render_requested=false`、`movie_graph_callback_executed=false`、`callback_receipt_written=false`、`callback_record_count=0`、`frames_rendered=0`、`new_frames_rendered=0`、`mrg_aov_output=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- S46 已取得 callback receipt/output hashes；后续必须扩展为 governed beauty/debug 或 multi-layer production AOV output，且 records 要包含 job/shot callback events、output path、frame range 和 source gate ids。
- 只有 output image/exr paths 与 hashes 存在并通过 schema/validator 后，才能把后续 gate 写成 MRG AOV/output evidence。
- 若同时推进 Data Channel，必须把 MRG callback receipt 与 S36/S37-S44/S58 Data Channel/toolchain blocker 分开登记。

### S46 `mrg_queue_execution_probe`

目标：把 S45 graph-bound readiness 推进到 command-line Movie Graph callback receipt + output-hash probe，但不把它写成 multi-layer production AOV compositing、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 callback receipt/output-hash probe gate。[ue_mrg_queue_execution_probe.latest.json](ue_mrg_queue_execution_probe.latest.json) 记录 `mrg_queue_callback_receipt_output_hashes`，`pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`graph_output_directory_overridden=true`、`job_created=true`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=2`、`new_frames_rendered=2`、`output_hash_count=2`、`unique_output_hash_count=1`、`mrg_aov_output=true`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- 修正 Movie Graph graph pass/output/callback path，让 queue job 同时产生 `AmaraToonS45MovieGraphCallback` receipt records 与 image/exr output paths。
- 只有 receipt records、output hashes、frame range 和 source gate ids 都通过 schema/validator 后，才能把后续 gate 写成 true Movie Render Graph callback/AOV output evidence。
- S46 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker；两条路线必须分开登记。

### S47 `mrg_beauty_debug_output_probe`

目标：把 S46 single render-layer/MRG AOV callback/output-hash probe 推进到 governed beauty/debug Movie Graph callback receipt + output-hash evidence across two layer jobs，但不把它写成 single-graph multi-layer production AOV compositing、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 governed beauty/debug callback receipt/output-hash probe gate。[ue_mrg_beauty_debug_output_probe.latest.json](ue_mrg_beauty_debug_output_probe.latest.json) 记录 `mrg_beauty_debug_callback_receipt_output_hashes`，`pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`layer_count=2`、`callback_record_count=8`、`frames_rendered=4`、`new_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=306593`、`governed_beauty_debug_output=true`、`mrg_aov_output=true`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- 若要升级为 production MRG AOV/compositing claim，必须把 two-job governed probe 替换为 single graph multi-layer output/compositing evidence，并记录 layer/AOV paths、hashes、frame ranges、callback records 和 source gate ids。
- S47 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker；两条路线必须分开登记。

### S48 `mrg_single_graph_multilayer_aov_probe`

目标：把 S47 governed beauty/debug two-job evidence 推进到 single-graph multi-layer Movie Graph topology + queue-job binding evidence，但不把它写成 render execution、callback receipt、output hashes、production AOV compositing、Data Channel、visible Niagara 或 final-quality evidence。

当前状态：已通过 topology/no-render gate。[ue_mrg_single_graph_multilayer_aov_probe.latest.json](ue_mrg_single_graph_multilayer_aov_probe.latest.json) 记录 `mrg_single_graph_multilayer_topology_bound_no_render`，`single_graph_config=true`、`job_count=1`、`output_branch_count=2`、`render_layer_node_count=2`、`beauty_branch_count=1`、`debug_branch_count=1`、`graph_preset_bound_to_queue_job=true`、`render_requested=false`、`callback_record_count=0`、`frames_rendered=0`、`output_hash_count=0`、`single_graph_multilayer_aov_output=false`、`multi_layer_production_aov_compositing=false`。

后续验收：

- S49 已执行 S48 single graph，并记录 `AmaraToonS45MovieGraphCallback` receipt records、beauty/debug layer output paths、frame ranges、hashes 和 source gate ids。
- S50/S51/S52/S53/S54/S55/S56/S57/S59/S60/S61/S62/S63/S64 已把 S49 branch/hash evidence 推进到 compositing semantics、reference composite image、review packet、review criteria contract、pending human-review slot manifest、request package、blank result-intake template、result-validation blocker、UE-internal compositing blocker snapshot、source/preflight/topology readiness、UE-internal composite output hashes 与 post-output production-validation blocker；只有 completed human art-direction review result、production compositing validation over S63/S64 output evidence 或 equivalent final composite validation 有独立证据后，才能升级成 production compositing quality claim。
- S48 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker；两条路线必须分开登记。

### S49 `mrg_single_graph_multilayer_execution_probe`

目标：把 S48 single-graph topology/no-render gate 推进到 single-graph Movie Graph execution + callback receipt + beauty/debug output hashes，但不把它写成 production AOV compositing semantics、Data Channel receipt、visible Niagara 或 final-quality evidence。

当前状态：已通过 single-graph execution/output-hash gate。[ue_mrg_single_graph_multilayer_execution_probe.latest.json](ue_mrg_single_graph_multilayer_execution_probe.latest.json) 记录 `mrg_single_graph_multilayer_callback_receipt_output_hashes`，`single_graph_config=true`、`job_count=1`、`jobs_created=1`、`render_requested=true`、`executor_finished=true`、`executor_success=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=4`、`new_frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=1`、`beauty_layer_output_hash_count=2`、`debug_layer_output_hash_count=2`、`single_graph_multilayer_aov_output=true`、`mrg_aov_output=true`、`multi_layer_production_aov_compositing=false`。

后续验收：

- production compositing quality claim 需要额外记录 real composite output render、final composite validation 与 review evidence，不能只依赖 S50 semantics manifest。
- S49 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker；两条路线必须分开登记。
- S49 不能替代 visible project-owned Niagara；S11/S44/S58 toolchain blocker 解除后仍需单独证明 Niagara system populated、visible、可 MRQ 回归。

### S50 `mrg_production_compositing_semantics_probe`

目标：把 S49 single-graph branch/callback/output-hash evidence 升级为可审计 production compositing semantics manifest，但不把它写成 rendered composite output、multi-layer production AOV compositing、Data Channel receipt、visible Niagara、production compositing quality 或 final-quality evidence。

当前状态：已通过 outside-Unreal semantics gate。[ue_mrg_production_compositing_semantics.latest.json](ue_mrg_production_compositing_semantics.latest.json) 记录 `mrg_production_compositing_semantics_manifest`，`source_gate_count=1`、`layer_semantics_count=2`、`layer_isolation_contract=true`、`composite_strategy_declared=true`、`production_aov_compositing_semantics=true`、`multi_layer_production_aov_compositing=false`、`composite_output_rendered=false`、`composite_image_written=false`、`quality_reviewed=false`、`frames_rendered=4`、`new_frames_rendered=0`、`output_hash_count=4`。

后续验收：

- S51 已写出 outside-Unreal reference composite output image，S52/S53/S54/S55/S56/S57 已补 review packet、criteria manifest、pending human-review slot manifest、request package、blank result-intake template 与 validation blocker，S59 已补 UE-internal compositing blocker snapshot，S60/S61/S62/S63/S64 已补 source/preflight/topology/output-hash/post-output blocker evidence；后续若要升级 production compositing quality，需要补 completed human art-direction review result、production compositing validation over S63/S64 output evidence、source layer inputs 和 rollback manifest。
- S50 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker；两条路线必须分开登记。
- S50 不能替代 visible project-owned Niagara；S11/S44/S58 toolchain blocker 解除后仍需单独证明 Niagara system populated、visible、可 MRQ 回归。

### S51 `mrg_reference_composite_output_probe`

目标：把 S50 semantics 推进到 outside-Unreal reference composite PNG/hash artifacts，但不把它写成 production compositing quality、runtime Data Channel receipt、visible Niagara 或 final-quality evidence。

当前状态：已通过 reference composite output gate。[ue_mrg_reference_composite_output.latest.json](ue_mrg_reference_composite_output.latest.json) 记录 `mrg_reference_composite_output_png_hashes`，`composite_output_count=2`、`composite_output_rendered=true`、`composite_image_written=true`、`output_hash_count=2`、`unique_output_hash_count=2`、`source_layer_count=2`、`source_frames_consumed=4`、`frames_rendered=2`、`new_frames_rendered=2`、`quality_reviewed=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- production compositing quality claim 仍需要 human art-direction review result、UE-internal production compositing evidence 或 equivalent final composite validation；不能只依赖 S51 reference artifact。
- S51 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker；两条路线必须分开登记。
- S51 不能替代 visible project-owned Niagara；S11/S44/S58 toolchain blocker 解除后仍需单独证明 Niagara system populated、visible、可 MRQ 回归。

### S52 `mrg_reference_composite_review_packet_probe`

目标：把 S51 reference composite outputs 推进到 outside-Unreal side-by-side review packet/contact-sheet PNG/hash artifacts，但不把它写成 production compositing quality、runtime Data Channel receipt、visible Niagara 或 final-quality evidence。

当前状态：已通过 review packet gate。[ue_mrg_reference_composite_review_packet.latest.json](ue_mrg_reference_composite_review_packet.latest.json) 记录 `mrg_reference_composite_review_packet_png_hashes`，`source_composite_count=2`、`review_packet_count=1`、`review_packet_written=true`、`review_packet_hash_count=1`、`review_panel_count=6`、`frames_review_ready=2`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- production compositing quality claim 仍需要 human art-direction review result、accept/reject criteria、UE-internal production compositing evidence 或 equivalent final composite validation；不能只依赖 S52 contact sheet packaging。
- S52 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker；两条路线必须分开登记。
- S52 不能替代 visible project-owned Niagara；S11/S44/S58 toolchain blocker 解除后仍需单独证明 Niagara system populated、visible、可 MRQ 回归。

### S53 `mrg_reference_composite_quality_criteria_probe`

目标：把 S52 contact sheet 推进到 blocking human-review criteria contract，明确后续 art-direction review 需要检查 layer alignment、toon style adherence、readability、artifact control 与 shot continuity。

当前状态：已通过 criteria manifest gate。[ue_mrg_reference_composite_quality_criteria.latest.json](ue_mrg_reference_composite_quality_criteria.latest.json) 记录 `mrg_reference_composite_quality_criteria_manifest`，`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`criteria_declared=true`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`primary_blocker=awaiting_human_art_direction_review`。

边界：
- S53 不是 human review result；它只声明 review contract。
- S53 不是 UE-internal production compositing validation；仍需要真正的 comp output/equivalent final composite evidence。
- S53 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker，也不能替代 visible project-owned Niagara。

### S54 `mrg_reference_composite_human_review_manifest_probe`

目标：把 S52 review packet 与 S53 criteria 推进到 pending human-review slot manifest，明确每条 blocking criterion 都有一个空的 pending slot，但不记录 human result、reviewer notes、approval 或 automated decision。

当前状态：已通过 pending human-review manifest gate。[ue_mrg_reference_composite_human_review_manifest.latest.json](ue_mrg_reference_composite_human_review_manifest.latest.json) 记录 `mrg_reference_composite_human_review_pending_manifest`，`source_gate_count=2`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`criterion_review_slot_count=5`、`pending_criterion_count=5`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`primary_blocker=awaiting_human_art_direction_review_result`。

边界：
- S54 不是 human review result 或 human art-direction approval；它只创建 pending slots。
- S54 不是 UE-internal production compositing validation；仍需要真正的 comp output/equivalent final composite evidence。
- S54 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker，也不能替代 visible project-owned Niagara。

### S55 `mrg_reference_composite_human_review_request_package_probe`

目标：把 S52 review packet、S53 criteria 与 S54 pending slots 导出为 reviewer-facing Markdown request package，并用文件大小和 SHA-256 证明 request artifact 已写出。

当前状态：已通过 human review request package gate。[ue_mrg_reference_composite_human_review_request_package.latest.json](ue_mrg_reference_composite_human_review_request_package.latest.json) 记录 `mrg_reference_composite_human_review_request_package`，`source_gate_count=3`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`requested_criterion_slot_count=5`、`review_request_package_count=1`、`review_request_package_written=true`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

边界：
- S55 不是 human review result 或 human art-direction approval；它只导出 request package。
- S55 不是 UE-internal production compositing validation；仍需要真正的 comp output/equivalent final composite evidence。
- S55 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker，也不能替代 visible project-owned Niagara。

### S56 `mrg_reference_composite_human_review_result_intake_package_probe`

目标：把 S55 request package 导出为可填写的 blank human-review result intake template，保证未来 reviewer result 有固定字段，但不记录 selected result、reviewer notes、reviewer initials、approval 或 automated decision。

当前状态：已通过 blank result-intake template gate。[ue_mrg_reference_composite_human_review_result_intake_package.latest.json](ue_mrg_reference_composite_human_review_result_intake_package.latest.json) 记录 `mrg_reference_composite_human_review_result_intake_package`，`source_gate_count=1`、`upstream_source_gate_count=3`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`requested_criterion_slot_count=5`、`result_intake_row_count=5`、`result_intake_package_count=1`、`result_intake_package_written=true`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

边界：
- S56 不是 human review result 或 human art-direction approval；它只导出 blank result-intake template。
- S56 不是 UE-internal production compositing validation；仍需要真正的 comp output/equivalent final composite evidence。
- S56 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker，也不能替代 visible project-owned Niagara。

### S57 `mrg_reference_composite_human_review_result_validation_blocker_probe`

目标：把 S56 blank result-intake template 转成 machine-checkable validation blocker，确保 blank 或 incomplete rows 不能被误写成 human review result。

当前状态：已通过 result-validation blocker gate。[ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json](ue_mrg_reference_composite_human_review_result_validation_blocker.latest.json) 记录 `mrg_reference_composite_human_review_result_validation_blocker`，`source_gate_count=1`、`upstream_source_gate_count=1`、`inherited_source_gate_count=3`、`review_packet_count=1`、`frames_review_ready=2`、`review_criterion_count=5`、`blocking_criterion_count=5`、`result_intake_row_count=5`、`completed_result_row_count=0`、`blocking_incomplete_row_count=5`、`result_validation_blocker_recorded=true`、`review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`automated_quality_decision=false`、`quality_reviewed=false`、`production_quality_approved=false`、`multi_layer_production_aov_compositing=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

边界：
- S57 不是 human review result 或 human art-direction approval；它只证明 S56 result artifact 仍 blank/incomplete。
- S57 不是 UE-internal production compositing validation；仍需要真正的 comp output/equivalent final composite evidence。
- S57 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker，也不能替代 visible project-owned Niagara。

### S59 `mrg_ue_internal_compositing_validation_blocker_probe`

目标：把 S50/S51/S57 组合成 UE-internal production compositing validation blocker，明确 outside-Unreal reference composite 与 blank human-review result 不能升级为 UE-internal compositing quality。

当前状态：已通过 UE-internal compositing validation blocker gate。[ue_mrg_ue_internal_compositing_validation_blocker.latest.json](ue_mrg_ue_internal_compositing_validation_blocker.latest.json) 记录 `mrg_ue_internal_compositing_validation_blocker`，`source_gate_count=3`、`source_composite_count=2`、`review_blocker_count=5`、`blocker_count=3`、`ue_internal_composite_output_available=false`、`outside_unreal_reference_composite_only=true`、`ue_internal_compositing_validation_passed=false`、`production_compositing_quality_validated=false`、`quality_reviewed=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`、`final_toon_quality_verified=false`、`frames_rendered=0`、`new_frames_rendered=0`。

边界：
- S59 不是 UE-internal composite output；它只证明当前缺失 UE-internal Movie Render Graph composite output。
- S59 不是 human review result 或 production quality approval；它继承 S57 的 blank/incomplete result blocker。
- S59 不能替代 S36/S37-S44/S58 Data Channel/toolchain blocker，也不能替代 visible project-owned Niagara。

### S36 `ndc_impact_frame_reuse_manifest`

目标：把 S18 `NDC_ToonImpact` listener/payload binding evidence 与 S35/S34 MRQ layer output hashes 归一成可审计 NDC impact-frame reuse manifest，但不把它写成 runtime Data Channel writes、runtime Data Channel receipt、真实 impact-frame render、visible Niagara、true Movie Render Graph callback execution、MRG AOV output 或 final-quality evidence。

当前状态：已通过 outside-Unreal NDC impact-frame reuse manifest gate。[ue_ndc_impact_frame_reuse_manifest.latest.json](ue_ndc_impact_frame_reuse_manifest.latest.json) 记录 `ndc_impact_frame_reuse_manifest_over_mrq_layers`，`source_gate_count=2`、`payload_count=20`、`expected_event_count=20`、`assigned_payload_count=20`、`callback_record_count=2`、`frames_rendered=4`、`mrq_frames_rendered=4`、`mrq_job_count=2`、`output_hash_count=4`、`unique_output_hash_count=3`、`output_total_bytes=418665`、`new_frames_rendered=0`。`runtime_payload_write=false`、`runtime_data_channel_receipt=false`、`impact_frame_rendered=false`、`movie_graph_callback_executed=false`、`mrg_aov_output=false`、`visible_niagara=false`、`final_toon_quality_verified=false`。

后续验收：

- 在 UE runtime path 写入 Data Channel payload，并记录 listener receipt counter 与 payload id/frame 对应关系。
- 用 receipt 结果驱动真实 impact-frame render，输出 frame/hash/pixel stats，而不是只复用 S35/S34 existing layer hashes。
- 若同时推进 Movie Render Graph，必须把 true callback/AOV output 与 S36 reuse manifest 分开登记。

## 对 `amara_local` 的实现顺序建议

| Sprint | Capability | 为什么现在做 | 退出条件 |
| --- | --- | --- | --- |
| T0 | `mrg_render_manifest_callback` | 已有 S12 surface 证据；S16 给出 PIE executor no-output blocker；S17/S19/S23 已给出 command-line nonblack PNG/hash，S24 已给出 proxy split manifest，S25 已给出 flipbook policy manifest，S26 已给出 atlas source PNG/hash，S27 已给出 atlas material binding，S28 已给出静态 atlas-card MRQ hash，S29 已给出 frame-index material graph setup，S30 已给出离散 FrameIndex state-delta MRQ hash，S31 已给出单个 MRQ job runtime playback hash，S32 已给出 Sequencer parameter MRQ hash，S33 已给出 S31/S32 playback render-budget manifest，S34 已给出 UE/MRQ layer output，S35 已给出 MRQ executor callback manifest fallback，S36 已给出 NDC impact-frame reuse manifest，S45 已给出 Movie Graph Execute Script node + callback class + queue graph preset binding readiness，S46 已给出 callback receipt/output-hash probe，S47 已给出 governed beauty/debug callback/output-hash probe，S48 已给出 single-graph multi-layer topology/no-render probe，S49 已给出 single-graph callback receipt/output-hash probe，S50 已给出 production compositing semantics/no-composite-render probe，S51 已给出 outside-Unreal reference composite output probe，S52 已给出 review packet probe，S53 已给出 quality criteria manifest，S54 已给出 pending human-review manifest，S55 已给出 human-review request package，S56 已给出 blank result-intake template，S57 已给出 result-validation blocker，S59 已给出 UE-internal compositing blocker snapshot，S60/S61/S62/S63/S64 已给出 source/preflight/topology/output-hash/post-output blocker evidence | S56/S57/S59/S60/S61/S62/S63/S64 已记录 review packet + blocking criteria + pending review slots + request package + blank result-intake template + validation blocker + pre-S63 missing-output blocker + source/preflight/topology readiness + UE-internal composite output hashes + post-output blocker；下一步是 completed human art-direction review result、production compositing validation over S63/S64 output evidence，或先解决 S58 toolchain blocker 后推进 Data Channel/visible Niagara，production quality evidence 存在前不能声明生产级 MRG compositing quality |
| T0 | `image_plate_2d_fx_layer` | 动漫 VFX 很多是 2D/平面层，绕开 S11 可先形成可见画面 | S13/S19/S23/S24/S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36 已通过，S37/S38/S39/S40/S41/S42/S43/S44/S58 已定位 NDC blocker/diagnostics/source-route/helper-source/BuildPlugin toolchain blocker 与 no-retry toolchain inventory blocker，S45 已定位 MRG graph-bound readiness，S46 已定位 callback receipt/output-hash probe，S47 已定位 governed beauty/debug output，S48 已定位 single-graph topology/no-render，S49 已定位 single-graph execution/output-hash，S50 已定位 production compositing semantics，S51 已定位 reference composite output，S52/S53/S54/S55/S56/S57 已定位 review packet、criteria manifest、pending review slots、request package、blank result-intake template 与 validation blocker，S59 已定位 UE-internal compositing blocker snapshot，S60/S61/S62/S63/S64 已定位 source/preflight/topology/output-hash/post-output blocker evidence；下一步是 completed human review result、production compositing validation over S63/S64 output evidence，或解决 C++ toolchain 后做 runtime Data Channel write/receipt + impact-frame render |
| T0 | `texture_source_2d_fx` / `texture_material_adherence` / `texture_material_import` / `texture_card_mrq` / `texture_card_layer_split` / `flipbook_tile_policy` / `flipbook_atlas_source` / `flipbook_atlas_material_import` / `flipbook_atlas_card_mrq` / `flipbook_atlas_frame_index_material` / `flipbook_atlas_frame_index_state_mrq` / `flipbook_atlas_runtime_playback_mrq` / `flipbook_atlas_sequencer_parameter_mrq` / `flipbook_atlas_render_budget` / `flipbook_atlas_layer_aov_mrq` / `flipbook_atlas_mrg_callback_manifest` / `mrg_callback_execution_probe` / `mrg_queue_execution_probe` / `mrg_beauty_debug_output_probe` / `mrg_single_graph_multilayer_aov_probe` / `mrg_single_graph_multilayer_execution_probe` / `mrg_production_compositing_semantics_probe` / `mrg_reference_composite_output_probe` / `mrg_reference_composite_review_packet_probe` / `mrg_reference_composite_quality_criteria_probe` / `mrg_reference_composite_human_review_manifest_probe` / `mrg_reference_composite_human_review_request_package_probe` / `mrg_reference_composite_human_review_result_intake_package_probe` / `mrg_reference_composite_human_review_result_validation_blocker_probe` / `ndc_impact_frame_reuse_manifest` / `ndc_runtime_write_receipt_probe` / `ndc_runtime_context_diagnostics_probe` / `ndc_runtime_layout_reference_probe` / `ndc_runtime_asset_internals_probe` / `ndc_runtime_handler_context_probe` / `ndc_runtime_source_route_map` / `ndc_runtime_cpp_helper_source` / `ndc_runtime_cpp_helper_build` / `ndc_runtime_cpp_toolchain_inventory` / `mrg_ue_internal_composite_execution_probe` / `mrg_ue_internal_composite_production_validation_blocker_probe` | S20 已生成 project-owned procedural PNG source/hash，focus burst SHA-256 `df0ee9eb984ebab4fe1ff2035690db76195ccaefb350dbf5c2c19932f5ad60bd`、sword slash SHA-256 `d117288fb1956de9054b47000d4445908a9471b8f5fed98109052f076c31434b`；S21 已生成 source-bound planned material adherence manifest；S22 已在 UE 内导入/加载 2 个 Texture2D 并绑定 2 个 material instance 的 `FXTexture` 参数；S23 已把两套 material instance 放入 card 并输出 texture-backed MRQ PNG/hash；S24 已把 S23/S19 output hashes 登记为 beauty/debug proxy split；S25 已把 source texture 映射成 planned flipbook tile policy；S26 已生成两张 atlas source PNG/hash；S27 已把 atlas 导入 UE Texture2D 并绑定 `FlipbookTexture` 与 scalar 参数；S28 已把 atlas material instances 放入静态 2D cards 并输出 MRQ PNG/hash；S29 已创建/加载 frame-index material graph/instance 并绑定 `FrameIndex` 与 atlas 参数；S30 已输出两个离散 FrameIndex 状态 MRQ/hash；S31 已输出单个 MRQ job runtime playback MRQ/hash；S32 已输出 Sequencer material parameter MRQ/hash；S33 已汇总 S31/S32 playback render budget；S34 已输出 UE/MRQ beauty/debug layer PNG/hash；S35 已登记 MRQ executor callback records 且 `new_frames_rendered=0`；S36 已把 20 个 NDC payloads 映射到 existing beauty/debug layer hashes 且 `runtime_data_channel_receipt=false`；S37/S38/S39/S40/S41/S42/S43/S44/S58 已记录 runtime blocker、method/context/asset-layout diagnostics、layout/reference configured-no-writer blocker、asset-internals handler-surface diagnostics、handler/context no-handler-acquired diagnostics、source-route map、helper source、BuildPlugin toolchain blocker 与 no-retry toolchain inventory blocker；S45 已记录 Movie Graph graph/callback binding readiness；S46 已记录 Movie Graph callback receipt/output-hash probe；S47 已记录 governed beauty/debug callback/output-hash probe；S48 已记录 single-graph multi-layer topology/no-render probe；S49 已记录 single-graph callback receipt/output-hash probe；S50 已记录 production compositing semantics/no-composite-render probe；S51 已记录 outside-Unreal reference composite output probe；S52 已记录 review packet probe；S53 已记录 quality criteria manifest；S54 已记录 pending human-review manifest；S55 已记录 human-review request package；S56 已记录 blank result-intake template；S57 已记录 result-validation blocker；S59/S60/S61/S62/S63/S64 已记录 UE-internal blocker/source/preflight/topology/output-hash/post-output blocker chain | 下一步补 human review result、production compositing validation over S63/S64 output evidence，或先解决 C++ toolchain 后做 runtime Data Channel write/receipt + impact-frame render |
| T1 | `asset_license_gate` 扩展到 render/live apply | A-COM/Fab/Epic 样例都需要私有/来源隔离 | 未登记 source 的外部 asset 不能 live apply |
| T1 | `niagara_data_channel_bridge` | 高频 impact 事件是动作国漫核心复利点 | `ndc_toon_impact_v1` 已有 listener asset/report；S37/S38/S39/S40/S41/S42/S43/S44/S58 已定位 runtime writer/context/layout-reference/handler-surface/acquisition blocker、source-backed raw-channel route、helper source、BuildPlugin toolchain blocker 和 no-retry toolchain inventory blocker；下一步必须先解决 toolchain，再取得 compiled helper + runtime write/receipt counter |
| T1 | `project_owned_visible_niagara` | S11 阻塞解除后才能称 project-owned FX | S15 证明 emitter handle + visible renderer |
| T2 | `niagara_sim_cache_build` / `niagara_flipbook_bake` | 只有 visible/authored system 后，cache/bake 才有有效输入 | multi-frame cache 或 flipbook texture 有 hash |
| T2 | `acom_private_dissection_report` | 用成熟样本校准 shot/FX/render 组织 | 私有 topology report，不提交样本资产 |

## 不能升级的 claim

- 不能把 S12 写成“已经渲染成功”；它只证明 MRG/MRQ surface 和 manifest 合同。
- 不能把 S16 写成“已经渲染成功”；它只证明 MRQ job/config/request/callback 已到达 no-output blocker。
- 不能把 S17 写成“最终 toon FX 成片成功”；它只证明 command-line MRQ 非黑 debug-layer 输出和 hash，不证明最终美术质量或 project-owned Niagara 可见。
- 不能把 S19 写成“two-card 最终 FX library 成片成功”；它只证明两张 project-owned debug 2D card 可通过 command-line MRQ 同帧输出和 hash，不证明 texture/flipbook、最终合成质量或 Niagara 可见。
- 不能把 S23 写成“texture-backed 最终 toon FX 成片成功”；它只证明 S22 Texture2D/material instance 可应用到两张 2D card 并通过 command-line MRQ 输出非黑 PNG/hash，不证明 true beauty/debug render-layer/AOV output、flipbook playback、visible Niagara、runtime Data Channel receipt 或最终合成质量。
- 不能把 S24 写成“beauty/debug render-layer 已完成”；它只证明 S23/S19 existing output hashes 的 proxy split manifest，不证明 true UE render layers、AOV output、production compositing quality、flipbook playback、visible Niagara、runtime Data Channel receipt 或 final toon quality。
- 不能把 S25 写成“flipbook playback 已完成”；它只证明 planned tile/fps/frame-count policy，不证明 generated atlas texture、Flipbook Baker output、UE material playback、MRQ output 或最终 toon 质量。
- 不能把 S26 写成“UE flipbook playback 已完成”；它只证明 generated atlas source PNG/hash，不证明 UE Texture2D import、Flipbook Baker output、UE material playback、MRQ output 或最终 toon 质量。
- 不能把 S27 写成“UE flipbook playback 已完成”；它只证明 UE atlas Texture2D import/material parameter binding，不证明 material playback、MRQ output、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S28 写成“UE flipbook playback 已完成”；它只证明静态 atlas-backed 2D card command-line MRQ PNG/hash，不证明 frame-index animation、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S29 写成“UE flipbook playback 已完成”；它只证明 frame-index atlas material graph/parameter setup，不证明 rendered frame-index animation、MRQ output、runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S30 写成“continuous Sequencer-driven flipbook playback 已完成”；它只证明两个离散 `FrameIndex` 状态的 command-line MRQ PNG/hash/pixel delta，不证明 runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S31 写成“Sequencer-driven flipbook parameter animation 已完成”；它只证明单个 MRQ job 中 runtime material time-node atlas playback PNG/hash/frame-index estimate，不证明 runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S32 写成“render-layer/AOV 或 Data Channel impact 已完成”；它只证明单个 MRQ job 中 Sequencer material parameter track 驱动 `FrameIndex` 的 PNG/hash/frame-index estimate，不证明 runtime Data Channel receipt、visible Niagara、true render layers/AOV output 或最终 toon 质量。
- 不能把 S33 写成“render-layer/AOV、Data Channel impact 或最终质量预算已完成”；它只证明 S31/S32 existing playback MRQ evidence 的 outside-Unreal render-budget manifest，且 `new_frames_rendered=0`。
- 不能把 S34 写成“MRG AOV、Data Channel impact 或最终质量已完成”；它只证明 fresh UE/MRQ beauty/debug layer PNG/hash evidence，且 `mrg_aov_output=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`。
- 不能把 S35 写成“true Movie Render Graph callback/AOV、Data Channel impact 或最终质量已完成”；它只证明 MRQ executor callback manifest over S34 layer outputs，且 `new_frames_rendered=0`、`movie_graph_callback_executed=false`、`mrg_aov_output=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false`。
- 不能把 S36 写成“runtime Data Channel receipt、Data Channel impact frame 或最终质量已完成”；它只证明 S18 payloads 到 S35/S34 existing MRQ layer output hashes 的 NDC impact-frame reuse manifest，且 `new_frames_rendered=0`、`runtime_payload_write=false`、`runtime_data_channel_receipt=false`、`impact_frame_rendered=false`、`visible_niagara=false`。
- 不能把 S37/S38/S39/S40/S41/S42/S43/S44/S58 写成“runtime Data Channel receipt 或 payload write 已完成”；S37 只证明 runtime write/read blocker，S38 只证明 method/context/asset-layout diagnostics，S39 只证明 layout/reference configured-no-writer blocker，S40 只证明 asset-internals handler-surface diagnostics，S41 只证明 handler/context no-handler-acquired diagnostics，S42 只证明 source-backed raw-channel helper candidate route，S43 只证明 helper source/toolchain-blocked evidence，S44 只证明 direct BuildPlugin toolchain-blocked evidence，S58 只证明 no-retry toolchain inventory blocker，且都没有 positive receipt、payload write success、impact-frame render 或 visible Niagara。
- 不能把 S45 写成“Movie Graph callback execution 或 MRG AOV 已完成”；它只证明 Movie Graph config asset、Execute Script node、Python callback class 与 queue-job graph preset binding readiness，且 `render_requested=false`、`movie_graph_callback_executed=false`、`callback_receipt_written=false`、`callback_record_count=0`、`frames_rendered=0`。
- 不能把 S46 写成“multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara 或 final-quality render 已完成”；它只证明 bounded Movie Graph callback receipt 与 single render-layer/MRG AOV PNG/hash evidence，且 `pipeline_class=MovieGraphPipeline`、`pipeline_init_route=direct_movie_graph_pipeline_initialize`、`graph_output_directory_overridden=true`、`movie_graph_callback_executed=true`、`callback_receipt_written=true`、`callback_record_count=4`、`frames_rendered=2`、`output_hash_count=2`、`unique_output_hash_count=1`。
- 不能把 S47 写成“single-graph multi-layer production AOV compositing、runtime Data Channel receipt、visible Niagara 或 final-quality render 已完成”；它只证明 governed beauty/debug Movie Graph callback receipt 与 output-hash evidence across two layer jobs，且 `layer_count=2`、`callback_record_count=8`、`frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=3`、`governed_beauty_debug_output=true`。
- 不能把 S48 写成“render execution、callback receipt、output hashes、single-graph multi-layer AOV output、production AOV compositing、runtime Data Channel receipt、visible Niagara 或 final-quality render 已完成”；它只证明 single-graph multi-layer Movie Graph topology 与 queue-job graph preset binding，且 `render_requested=false`、`callback_record_count=0`、`frames_rendered=0`、`output_hash_count=0`、`single_graph_multilayer_aov_output=false`、`multi_layer_production_aov_compositing=false`。
- 不能把 S49 写成“production AOV compositing、runtime Data Channel receipt、visible Niagara 或 final-quality render 已完成”；它只证明 single-graph Movie Graph callback receipt 与 role-labelled beauty/debug output-hash evidence，且 `job_count=1`、`callback_record_count=4`、`frames_rendered=4`、`output_hash_count=4`、`unique_output_hash_count=1`、`beauty_layer_output_hash_count=2`、`debug_layer_output_hash_count=2`、`single_graph_multilayer_aov_output=true`、`mrg_aov_output=true`、`multi_layer_production_aov_compositing=false`。
- 不能把 S50 写成“rendered composite output、production compositing quality、runtime Data Channel receipt、visible Niagara 或 final-quality render 已完成”；它只证明 production compositing semantics manifest，且 `composite_output_rendered=false`、`composite_image_written=false`、`quality_reviewed=false`。
- 不能把 S51 写成“production compositing quality、runtime Data Channel receipt、visible Niagara 或 final-quality render 已完成”；它只证明 outside-Unreal reference composite PNG/hash validation，且 `composite_output_count=2`、`output_hash_count=2`、`unique_output_hash_count=2`、`quality_reviewed=false`、`multi_layer_production_aov_compositing=false`。
- 不能把 S52/S53/S54/S55/S56/S57/S59/S60/S61/S62/S63/S64/S65/S66/S67 写成“human review result、production quality approval、UE-internal production compositing validation、runtime Data Channel receipt、visible Niagara 或 final-quality render 已完成”；S52 只证明 review packet/contact-sheet packaging，S53 只证明 blocking quality criteria manifest，S54 只证明 pending human-review slot manifest，S55 只证明 hash-verified human review request package，S56 只证明 blank human-review result intake package，S57 只证明 blank/incomplete result-validation blocker，S59 只证明 UE-internal compositing validation blocker snapshot，S60/S61/S62 只证明 source/preflight/topology readiness，S63 只证明 UE-internal composite execution/output hashes，S64 只证明 post-output production-validation blocker，S65 只证明 validator-facing production-validation request package，S66 只证明 blank production-validation result-intake template，S67 只证明 blank production-validation result-validation blocker，且 `review_result_recorded=false`、`human_review_performed=false`、`review_decision=pending`、`ue_internal_compositing_validation_passed=false`、`production_compositing_validation_recorded=false`、`quality_reviewed=false`、`production_quality_approved=false`。
- 不能把 S9 写成“本地 project-owned Niagara 可见 FX”；它只证明 template-derived immediate Sim Cache 1 帧。
- 不能把 A-COM、Niagara Examples、Game Animation Sample 写成 project-owned 资产来源；它们只能私有导入、拆解、benchmark 或重新实现。
- 不能把 commercial Fab pack 评分写成采购许可；每个订单页/EULA 仍需单独登记。
- 不能把 VDB/SVT 放进 Phase T0 DoD；它应等 MRQ manifest、可见 FX、cache/bake 基线稳定后进入 Phase 2。

S68 补充：`ue_mrg_ue_internal_composite_quality_release_blocker.latest.json` 已把 S57/S67 汇总为 quality-release blocker，记录 `human_review_blocking_incomplete_row_count=5`、`production_validation_blocking_incomplete_row_count=4`、`quality_release_blocker_count=2`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`validation_decision=pending`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S68 的可审计路线仍停在 release-blocked 状态；下一步不是质量通过，而是 completed human review result、actual production compositing validation result，或先解决 S58 toolchain blocker 后推进 Data Channel receipt。

S69 补充：`ue_mrg_ue_internal_composite_dual_result_completion_handoff.latest.json` 已把 S56 human-review intake、S66 production-validation intake 与 S68 release blocker 汇总为 manual completion handoff，记录 `intake_artifact_count=2`、`human_review_required_row_count=5`、`production_validation_required_row_count=4`、`completion_requirement_count=9`、`manual_completion_handoff_recorded=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S69 仍是 handoff/release-blocked 路线；下一步是人工完成并验证两个 result artifacts。

S72 补充：`ue_mrg_ue_internal_composite_completed_result_artifact_submission_preflight.latest.json` 已把 S71 blocker 固化成当前 completed-artifact submission preflight，记录 `expected_submission_file_count=2`、`existing_submission_file_count=0`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`missing_completed_artifact_count=2`、`completed_artifacts_available_for_validation=false`、`completed_result_artifact_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S72 仍不是 production quality approval；下一步仍是提交匹配 S70 contract 和 S72 path preflight 的 completed artifacts，再由后续 gate 验证内容。

S73 补充：`ue_mrg_ue_internal_composite_completed_result_artifact_content_contract.latest.json` 已把 S72 path preflight 固化成 completed-artifact Markdown content contract，记录 `content_contract_count=2`、`required_markdown_artifact_count=2`、`total_required_field_count=14`、`existing_submission_file_count=0`、`content_validated_artifact_count=0`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`completed_artifact_content_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S73 仍不是 production quality approval；下一步仍是提交符合 S73 content contract 的 completed S56/S66 artifacts，再做内容验证。

S74 补充：`ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_blocker.latest.json` 已把 S73 content contract 固化成当前 content-validation blocker，记录 `content_validation_blocker_row_count=2`、`content_validation_attempted_count=0`、`existing_submission_file_count=0`、`content_validated_artifact_count=0`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`completed_artifact_content_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S74 仍不是 production quality approval；下一步仍是提交符合 S73 content contract 的 completed S56/S66 artifacts，再重新运行内容验证。

S75 补充：`ue_mrg_ue_internal_composite_completed_result_artifact_content_validation_retry_precondition.latest.json` 已把 S74 content-validation blocker 固化成当前 retry-precondition blocker，记录 `content_validation_retry_precondition_row_count=2`、`content_validation_retry_allowed_count=0`、`content_validation_retry_blocked_count=2`、`content_validation_retry_attempted_count=0`、`content_validation_attempted_count=0`、`existing_submission_file_count=0`、`content_validated_artifact_count=0`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`content_validation_retry_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S75 仍不是 production quality approval；下一步仍是提交符合 S73 content contract 的 completed S56/S66 artifacts，再重新运行内容验证。

S76 补充：`ue_ndc_runtime_cpp_helper_build_retry_precondition.latest.json` 已把 S58 no-retry toolchain inventory 固化成当前 BuildPlugin retry-precondition blocker，记录 `build_retry_precondition_row_count=2`、`build_retry_allowed_count=0`、`build_retry_blocked_count=2`、`build_retry_attempted_count=0`、`build_retry_allowed=false`、`build_retry_blocked=true`、`build_retry_attempted=false`、`build_attempted=false`、`helper_compile_reached=false`、`compiled_helper_available=false`、`python_function_available=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 Data Channel 路线仍不是 BuildPlugin retry 或 runtime receipt；下一步仍是安装或指向 UE 5.8 支持的 C++ toolchain，再重跑 S44。

S71 补充：`ue_mrg_ue_internal_composite_completed_result_artifact_validation_blocker.latest.json` 已把 S70 contract 固化成当前 completed-artifact validation blocker，记录 `artifact_validation_blocker_row_count=2`、`completed_artifact_submission_count=0`、`completed_result_artifact_count=0`、`missing_completed_artifact_count=2`、`completed_artifacts_available_for_validation=false`、`completed_result_artifact_validation_blocked=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S71 仍不是 production quality approval；下一步仍是提交匹配 S70 contract 的 completed artifacts，再由后续 gate 验证。

S70 补充：`ue_mrg_ue_internal_composite_completed_result_artifact_contract.latest.json` 已把 S69 handoff 固化成两个未来 completed-result artifact contract，记录 `artifact_contract_count=2`、`completion_requirement_count=9`、`completed_result_artifact_count=0`、`ready_to_validate_completed_artifacts=true`、`quality_release_blocked=true`、`completed_human_review_result=false`、`completed_production_compositing_validation_result=false`、`production_quality_approved=false`、`runtime_data_channel_receipt=false`、`visible_niagara=false` 与 `final_toon_quality_verified=false`。因此 S17-S70 仍不是 production quality approval；下一步是提交匹配合同的 completed artifacts，再由后续 gate 验证。

## 当前最短路径

1. **S13 已完成第一层证据**：`fx_manga_focus_burst_v1` 已有 project-owned 2D proxy material、preview actor、sequence binding。
2. **S17-S76 的可审计 render/Movie Graph/toolchain 路线已分层落地，S18/S20/S21/S22 的输入与素材绑定 gate 也已落地**：S17/S19/S23/S30-S34/S46/S47/S49/S51/S63 提供 PNG/hash 或 callback/output evidence，S24-S29/S33/S35/S36/S45/S48/S50/S52/S53/S54/S55/S56/S57/S59/S60/S61/S62/S64/S65/S66/S67/S68/S69/S70/S71/S72/S73/S74/S75 提供 proxy、policy、topology、budget、manifest、semantics、review-packet、criteria、pending-review-slot、request-package、result-intake-template、validation-blocker、UE-internal-compositing-validation-blocker、executor-source、live-preflight、graph-topology readiness、post-output production-validation blocker、production-validation request-package、production-validation result-intake-template、production-validation result-validation blocker、quality-release blocker、dual-result handoff、completed-artifact contract、missing-artifact validation blocker、submission-path preflight、Markdown content-contract、content-validation blocker 或 content-validation retry-precondition blocker evidence，S37-S44/S58/S76 把 Data Channel blocker 收窄到 source-backed raw-channel route、helper source、direct BuildPlugin toolchain blocker、no-retry toolchain inventory blocker 与 BuildPlugin retry-precondition blocker。下一步若走 MRG 质量路线，需要 completed human art-direction review result 与 actual production compositing validation result；若走交互路线，需要先解决 C++ toolchain 后做 Data Channel runtime write/receipt + impact-frame render。
3. **S67 已完成 post-S66 production-validation result-validation blocker gate**：当前 render frontier 已推进到 outside-Unreal review packet + blocking criteria contract + pending review slots + hash-verified request package + blank result-intake template + result-validation blocker + UE-internal Movie Graph composite output hashes + post-output blocker + validator-facing production-validation request package + blank production-validation result-intake template + blank production-validation result-validation blocker；下一步若走 MRG 质量路线，需要 completed human art-direction review result 与 actual production compositing validation result，若走交互路线则先解决 S58 toolchain blocker，再继续 Data Channel runtime receipt 与 visible project-owned Niagara。
4. **解决 S11/S44/S58/S76 toolchain**：只有 wrapper/plugin build 跑通并暴露 helper 后，才继续 project-owned Niagara graph authoring 或 Data Channel positive receipt gate。
5. **再做 Sim Cache/Flipbook**：输入必须是可见 authored FX，否则 cache/bake 只会继续停在 asset shell 或空 capture。
6. **最后导入私有样本**：A-COM、Niagara Examples、Game Animation Sample 用于校准结构和 timing，不阻塞 R0 可审计闭环。
