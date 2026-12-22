#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "UGTools.generated.h"
/** Small doors for the build scripts. Editor only in effect. */
UCLASS() class UNDERGLASS_API UUGTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	/** Exact UVs (bend data lives there), Nanite on or off, collision style. Rebuilds once. */
	UFUNCTION(BlueprintCallable, Category="Underglass") static bool PrepareMesh(class UStaticMesh* Mesh, bool bNanite, bool bComplexCollision);
	/** Creates /Game/Tex/RT_Wet, the water field every surface reads. */
	UFUNCTION(BlueprintCallable, Category="Underglass") static class UTextureRenderTargetVolume* WetTexture();
	/** Real relief: turns on Nanite displacement and wires the material's displacement input. */
	UFUNCTION(BlueprintCallable, Category="Underglass") static bool Displace(class UMaterial* M, class UMaterialExpression* E, float MagnitudeCm, float Center);
};
