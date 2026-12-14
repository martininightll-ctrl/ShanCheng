using UnrealBuildTool;
public class ShanChengEditor : ModuleRules
{
    public ShanChengEditor(ReadOnlyTargetRules target) : base(target)
    {
        PrivateIncludePaths.Add(System.IO.Path.Combine(EngineDirectory, "Plugins/FX/Niagara/Source/Niagara/Internal"));
        PrivateIncludePaths.Add(System.IO.Path.Combine(EngineDirectory, "Plugins/FX/Niagara/Source/NiagaraShader/Internal"));
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;
        PrivateDependencyModuleNames.AddRange(new[]{ "Core", "CoreUObject", "Engine", "ShanCheng", "UnrealEd", "AssetRegistry", "AssetTools", "MeshDescription", "StaticMeshDescription", "MeshConversion", "SkeletalMeshUtilitiesCommon", "SkeletalMeshDescription", "AnimationCore", "MeshUtilitiesCommon", "ImageWrapper", "ImageCore", "Landscape", "MaterialEditor", "LevelSequence", "MovieScene", "MovieSceneTracks", "Json", "JsonUtilities", "CinematicCamera", "Projects", "PhysicsCore","Niagara","NiagaraShader","RHI","RenderCore" });
    }
}
