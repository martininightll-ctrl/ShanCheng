using UnrealBuildTool;
public class ShanCheng : ModuleRules
{
    public ShanCheng(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;
        if (target.Platform==UnrealTargetPlatform.Win64) AddEngineThirdPartyPrivateStaticDependencies(target, "nvEncode");
        PublicDependencyModuleNames.AddRange(new[]{ "Core", "CoreUObject", "Engine", "InputCore", "Json", "JsonUtilities", "CinematicCamera", "MovieScene", "MovieSceneTracks", "LevelSequence", "Niagara", "Landscape", "ChaosVehicles", "PhysicsCore", "RenderCore", "RHI", "MovieSceneCapture", "Slate", "SlateCore" });
    }
}
