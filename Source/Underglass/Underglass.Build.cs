using UnrealBuildTool;
public class Underglass : ModuleRules
{
	public Underglass(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		CppStandard = CppStandardVersion.Cpp20; bUseUnity = false; // many hands, many small static helpers: every file stands alone
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine","AssetRegistry", "InputCore", "ProceduralMeshComponent", "PhysicsCore", "Chaos", "Json" });
		PrivateDependencyModuleNames.AddRange(new[] { "Projects", "Slate", "SlateCore", "UMG", "RHI", "RenderCore", "AudioMixer", "SignalProcessing", "ApplicationCore" });
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
