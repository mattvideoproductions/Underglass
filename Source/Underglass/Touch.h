#pragma once
#include "Subsystems/WorldSubsystem.h"
#include "Touch.generated.h"
class UStaticMeshComponent; class UInstancedStaticMeshComponent; class AJelly; class AActor; class UPointLightComponent;

/**
 * Whatever a player tries, something true happens. At run time every mesh in the level gets a voice from its material,
 * and the things that had no answer get one from their name: moss dents, soil crumbles, feathers fly, empty shells crunch,
 * paper folds, the spectacles burn. Nothing in the other files has to change.
 */
UCLASS() class UNDERGLASS_API UTouch : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual bool ShouldCreateSubsystem(UObject* O) const override; virtual void OnWorldBeginPlay(UWorld& W) override; virtual void Tick(float Dt) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UTouch,STATGROUP_Tickables); }
	enum class EAct : uint8 { Voice, Sway, Squash, Clods, Ring, Flutter, Dangle, Fold, Crunch };
	struct FItem
	{
		TWeakObjectPtr<UStaticMeshComponent> Comp; int32 Index=-1; FString Name,Stuff,Class; EAct Act=EAct::Voice; bool bSolid=true,bHidden=false,bActive=false;
		FTransform Home,Now; FBox Box; double Ready=0; /* Clock time it may speak again */ uint32 Stamp=0; int32 Says=0;
		FVector2D A=FVector2D::ZeroVector,AV=FVector2D::ZeroVector; float D=0,DV=0,Set=0; FVector V=FVector::ZeroVector,W=FVector::ZeroVector; float Still=0;
	};
	TArray<FItem> Items; float Ms=0; bool bOff=false;
	// the table's measuring stick: one thing, one try
	struct FProbe{int32 K=-1;TArray<TPair<TWeakObjectPtr<UStaticMeshComponent>,FTransform>> Was;TArray<float> Data;float Moved=0,Turned=0,Scaled=0,Wet=0;int32 Says=0;bool Reached=false,Hidden=false;} Probe;
	bool Go(const FString& Name,float Speed); void End(const FString& Try); void Watch(); void List() const; int32 Pick(const FString& Name) const;
	void Build(); FTransform Read(const FItem& It) const; void Write(FItem& It,const FTransform& T); float PathDist(const FVector& P) const;
private:
	TMap<FIntPoint,TArray<int32>> Grid,Soft; /* Soft: only what the physics scene cannot find */ double Clock=0; TArray<int32> Active; TMap<TWeakObjectPtr<UPrimitiveComponent>,TArray<int32>> ByComp;
	TWeakObjectPtr<AJelly> J; uint32 Frame=0; float Sound=8,BuildIn=.5f,Sizzle=0; bool bBuilt=false,bBound=false,bClench=false;
	TWeakObjectPtr<AActor> Host; TWeakObjectPtr<UInstancedStaticMeshComponent> Crumbs,Twine; struct FBit{FVector P,V;float S;FQuat Q;float Age=0;bool Live=true;int32 Ism;}; TArray<FBit> Bits; int32 NextBit=0;
	TArray<FVector> Spots; TArray<TWeakObjectPtr<UPointLightComponent>> SpotLights; TWeakObjectPtr<UStaticMeshComponent> Ball; FVector BallAt=FVector::ZeroVector; int32 Strands=0;
	void File(TMap<FIntPoint,TArray<int32>>& M,const FBox& B,int32 K); void Meet(FItem& It,const FVector& At,float Speed); void Act(int32 I,float Dt); void Voice(FItem& It,const FVector& At,float Power); void Crumble(const FVector& At,int32 Count,float Scale,const FVector& Push);
};
