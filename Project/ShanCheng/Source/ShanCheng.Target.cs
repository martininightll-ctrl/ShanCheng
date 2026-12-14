using UnrealBuildTool;
public class ShanChengTarget : TargetRules
{
    public ShanChengTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.Add("ShanCheng");
    }
}
