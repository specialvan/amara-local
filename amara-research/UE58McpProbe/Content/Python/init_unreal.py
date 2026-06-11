import unreal
import AmaraToonMRQCommandlineExecutor
import AmaraToonS19TwoCardMRQExecutor
import AmaraToonS23TextureCardMRQExecutor
import AmaraToonS28FlipbookAtlasCardMRQExecutor
import AmaraToonS30FrameIndexStateMRQExecutor
import AmaraToonS31RuntimePlaybackMRQExecutor
import AmaraToonS32SequencerParameterMRQExecutor
import AmaraToonS34LayerAOVMRQExecutor
import AmaraToonS45MovieGraphCallback
import AmaraToonS46MovieGraphQueueExecutor
import AmaraToonS47MovieGraphBeautyDebugExecutor
import AmaraToonS49SingleGraphMultilayerExecutor
import AmaraToonS60UEInternalCompositeExecutor


def cmd_param(name, default=None):
    try:
        _, _, params = unreal.SystemLibrary.parse_command_line(unreal.SystemLibrary.get_command_line())
        for key, value in params.items():
            if key.lower() == name.lower():
                return value
    except Exception:
        pass
    return default


executor_name = str(cmd_param("AmaraToonExecutor", "S17")).lower()
if executor_name in {
    "s60",
    "s60mrg",
    "s60_mrg",
    "s60composite",
    "s60_composite",
    "s60ueinternalcomposite",
    "s60_ue_internal_composite",
    "s60ueinternal",
    "s60_ue_internal",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS60UEInternalCompositeExecutor.AmaraToonS60UEInternalCompositeExecutor
    unreal.log("Amara S60 UE-internal composite Movie Graph command-line executor registered.")
elif executor_name in {
    "s49",
    "s49mrg",
    "s49_mrg",
    "s49singlegraph",
    "s49_single_graph",
    "s49singlegraphmultilayer",
    "s49_single_graph_multilayer",
    "s49mrgsinglegraph",
    "s49_mrg_single_graph",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS49SingleGraphMultilayerExecutor.AmaraToonS49SingleGraphMultilayerExecutor
    unreal.log("Amara S49 single-graph multi-layer Movie Graph command-line executor registered.")
elif executor_name in {
    "s47",
    "s47mrg",
    "s47_mrg",
    "s47beautydebug",
    "s47_beauty_debug",
    "s47moviegraphbeautydebug",
    "s47_movie_graph_beauty_debug",
    "s47mrgbeautydebug",
    "s47_mrg_beauty_debug",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS47MovieGraphBeautyDebugExecutor.AmaraToonS47MovieGraphBeautyDebugExecutor
    unreal.log("Amara S47 Movie Graph beauty/debug command-line executor registered.")
elif executor_name in {
    "s46",
    "s46mrg",
    "s46_mrg",
    "s46moviegraph",
    "s46_movie_graph",
    "s46moviegraphqueue",
    "s46_movie_graph_queue",
    "s46mrgqueue",
    "s46_mrg_queue",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS46MovieGraphQueueExecutor.AmaraToonS46MovieGraphQueueExecutor
    unreal.log("Amara S46 Movie Graph queue command-line executor registered.")
elif executor_name in {
    "s34",
    "s34layer",
    "s34_layer",
    "s34layeraov",
    "s34_layer_aov",
    "s34layeraovmrq",
    "s34_layer_aov_mrq",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS34LayerAOVMRQExecutor.AmaraToonS34LayerAOVMRQExecutor
    unreal.log("Amara S34 layer/AOV command-line MRQ executor registered.")
elif executor_name in {
    "s32",
    "s32sequencer",
    "s32_sequencer",
    "s32sequencerparameter",
    "s32_sequencer_parameter",
    "s32sequencerparametermrq",
    "s32_sequencer_parameter_mrq",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS32SequencerParameterMRQExecutor.AmaraToonS32SequencerParameterMRQExecutor
    unreal.log("Amara S32 Sequencer-parameter command-line MRQ executor registered.")
elif executor_name in {
    "s31",
    "s31runtime",
    "s31_runtime",
    "s31runtimeplayback",
    "s31_runtime_playback",
    "s31runtimeplaybackmrq",
    "s31_runtime_playback_mrq",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS31RuntimePlaybackMRQExecutor.AmaraToonS31RuntimePlaybackMRQExecutor
    unreal.log("Amara S31 runtime-playback command-line MRQ executor registered.")
elif executor_name in {
    "s30",
    "s30frameindex",
    "s30_frame_index",
    "s30frameindexstate",
    "s30_frame_index_state",
    "s30frameindexstatemrq",
    "s30_frame_index_state_mrq",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS30FrameIndexStateMRQExecutor.AmaraToonS30FrameIndexStateMRQExecutor
    unreal.log("Amara S30 frame-index-state command-line MRQ executor registered.")
elif executor_name in {
    "s28",
    "s28atlascard",
    "s28_atlas_card",
    "s28flipbookatlascard",
    "s28_flipbook_atlas_card",
    "s28flipbookatlascardmrq",
}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS28FlipbookAtlasCardMRQExecutor.AmaraToonS28FlipbookAtlasCardMRQExecutor
    unreal.log("Amara S28 flipbook-atlas-card command-line MRQ executor registered.")
elif executor_name in {"s23", "s23texturecard", "s23_texture_card", "s23texturecardmrq"}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS23TextureCardMRQExecutor.AmaraToonS23TextureCardMRQExecutor
    unreal.log("Amara S23 texture-card command-line MRQ executor registered.")
elif executor_name in {"s19", "s19twocard", "s19_two_card"}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS19TwoCardMRQExecutor.AmaraToonS19TwoCardMRQExecutor
    unreal.log("Amara S19 two-card command-line MRQ executor registered.")
else:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonMRQCommandlineExecutor.AmaraToonMRQCommandlineExecutor
    unreal.log("Amara S17 command-line MRQ executor registered.")
