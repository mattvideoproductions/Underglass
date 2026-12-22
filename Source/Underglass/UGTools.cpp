#include "UGTools.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "Engine/TextureRenderTargetVolume.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpression.h"
#include "Wet.h"
#include "UObject/Package.h"
#include "AssetRegistry/AssetRegistryModule.h"
bool UUGTools::PrepareMesh(UStaticMesh*M,bool bNanite,bool bComplex)
{
#if WITH_EDITOR
	if(!M||M->GetNumSourceModels()<1)return false;auto&B=M->GetSourceModel(0).BuildSettings;B.bUseFullPrecisionUVs=true;B.bGenerateLightmapUVs=false;B.bRecomputeNormals=false;B.bRecomputeTangents=true;B.DistanceFieldResolutionScale=1.f;
	FMeshNaniteSettings N=M->GetNaniteSettings();N.bEnabled=bNanite;M->SetNaniteSettings(N);M->CreateBodySetup();M->GetBodySetup()->CollisionTraceFlag=bComplex?CTF_UseComplexAsSimple:CTF_UseDefault;M->PostEditChange();M->MarkPackageDirty();return true;
#else
	return false;
#endif
}

UTextureRenderTargetVolume* UUGTools::WetTexture()
{
	if(auto*T=LoadObject<UTextureRenderTargetVolume>(nullptr,TEXT("/Game/Tex/RT_Wet.RT_Wet"),nullptr,LOAD_NoWarn|LOAD_Quiet)){if(T->SRGB){T->bForceLinearGamma=true;T->SRGB=false;T->UpdateResourceImmediate(true);T->MarkPackageDirty();}return T;}
	UPackage*P=CreatePackage(TEXT("/Game/Tex/RT_Wet"));auto*T=NewObject<UTextureRenderTargetVolume>(P,TEXT("RT_Wet"),RF_Public|RF_Standalone);T->ClearColor=FLinearColor::Black;T->Init(AWet::NX,AWet::NY,AWet::NZ,PF_R8G8);T->bForceLinearGamma=true;T->SRGB=false;T->UpdateResourceImmediate(true);
#if WITH_EDITOR
	FAssetRegistryModule::AssetCreated(T);
#endif
	P->MarkPackageDirty();return T;
}
bool UUGTools::Displace(UMaterial*M,UMaterialExpression*E,float Mag,float Center)
{
#if WITH_EDITOR
	if(!M||!E)return false;M->bEnableTessellation=true;M->DisplacementScaling.Magnitude=Mag;M->DisplacementScaling.Center=Center;M->GetEditorOnlyData()->Displacement.Expression=E;M->GetEditorOnlyData()->Displacement.OutputIndex=0;return true;
#else
	return false;
#endif
}
