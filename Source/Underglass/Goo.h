#pragma once
#include "GameFramework/Actor.h"
#include "Gel/GooFluid.h"
#include "Goo.generated.h"
class UInstancedStaticMeshComponent; class UDecalComponent; class AJelly; class UMaterialParameterCollection;
/** Everything the jelly leaves behind and stirs up: droplets, strands, wet trail, dust. One actor, pooled, no per-particle objects. */
UCLASS() class UNDERGLASS_API AGoo : public AActor
{
	GENERATED_BODY()
public:
	AGoo(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	static AGoo* Get(const UWorld* W);
	void Burst(const FVector& P,const FVector& N,float Power,int32 Count,float RMin,float RMax,const FVector& Carry); void Dust(const FVector& P,const FVector& N,float Power,int32 Count,float Size=30,FLinearColor Tint=FLinearColor(.42,.36,.28)); void Stain(const FVector& P,const FVector& N,float Size,float Life);
	/** Thick liquid thrown out of a landing or a tear: a crown of fingers that webs, beads and slumps. */
	void Crown(const FVector& P,const FVector& N,float Power,int32 Count,float Ring,const FVector& Carry); void Tears(); int32 LiquidCount() const { return Liquid.D.size(); } int32 LiquidPeak=0,BondPeak=0; float LiquidMs=0,LiquidWorst=0;
	int32 DropCount() const { return Drops.Num(); } float Ms=0;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DropMesh; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> StrandMesh; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DustMesh; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Motes;
private:
	Gel::GooFluid Liquid; Gel::GooSkin Skin_; float Acc=0; float Late=.016f; UPROPERTY() TObjectPtr<class UProceduralMeshComponent> LiquidMesh; struct FRide{TWeakObjectPtr<UPrimitiveComponent> C;FTransform T;}; TArray<FRide> Rides; TMap<const UPrimitiveComponent*,int32> RideOf; FCriticalSection RideCs; void TickLiquid(float Dt); TArray<FVector> LP_,LN_; TArray<FLinearColor> LC_; TArray<int32> LI_;
	void OnJelly(const struct FJellyEvent& E);
	struct FDrop{FVector P,V,N;float R,Age=0,Life=14,Squash=0,Yaw=0;bool Stuck=false;TWeakObjectPtr<UPrimitiveComponent> On;FVector LP,LN;float Drip=0;}; TArray<FDrop> Drops;
	struct FStrand{FVector A;int32 V;float Max,Age=0,W;TWeakObjectPtr<UPrimitiveComponent> On;}; TArray<FStrand> Strands; TArray<bool> WasOn; TArray<FVector> WasP;
	struct FPuff{FVector P,V;float R,Age=0,Life,Seed,A;FLinearColor C;}; TArray<FPuff> Puffs;
	UDecalComponent* MakeStain(); UPROPERTY() TArray<TObjectPtr<UDecalComponent>> Decals; int32 NextDecal=0; UPROPERTY() TObjectPtr<UMaterialInterface> StainMat; UPROPERTY() TObjectPtr<UMaterialParameterCollection> World_;
	TWeakObjectPtr<AJelly> J; FVector LastTrail=FVector::ZeroVector; FRandomStream Rs{5}; struct FPast{FVector P;float T;float R;}; TArray<FPast> Past; float PastT=0;
};
