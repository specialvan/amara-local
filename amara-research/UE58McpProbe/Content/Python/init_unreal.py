import unreal
import AmaraToonMRQCommandlineExecutor
import AmaraToonS19TwoCardMRQExecutor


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
if executor_name in {"s19", "s19twocard", "s19_two_card"}:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonS19TwoCardMRQExecutor.AmaraToonS19TwoCardMRQExecutor
    unreal.log("Amara S19 two-card command-line MRQ executor registered.")
else:
    unreal.get_default_object(
        unreal.MoviePipelinePythonHostExecutor
    ).executor_class = AmaraToonMRQCommandlineExecutor.AmaraToonMRQCommandlineExecutor
    unreal.log("Amara S17 command-line MRQ executor registered.")
