using UnrealBuildTool;
public class ShanChengEditorTarget : TargetRules
{
    public ShanChengEditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.AddRange(new[]{ "ShanCheng", "ShanChengEditor" });
    }
}
