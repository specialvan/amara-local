using UnrealBuildTool;

public class AmaraToonNiagaraAuthoring : ModuleRules
{
    public AmaraToonNiagaraAuthoring(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(
            new string[]
            {
                "Core",
                "CoreUObject",
                "Engine",
                "Niagara",
            }
        );

        PrivateDependencyModuleNames.AddRange(
            new string[]
            {
                "AssetTools",
                "Json",
                "JsonUtilities",
                "NiagaraEditor",
                "UnrealEd",
            }
        );
    }
}
