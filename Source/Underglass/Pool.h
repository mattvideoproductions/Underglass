#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Pool.generated.h"
// A small body of water with real waves: a height field that carries momentum, pushed about by whatever is in it, and pushing back.
UCLASS() class UNDERGLASS_API APool : public AActor
{
	GENERATED_BODY()
public:
	APool(); virtual void Tick(float Dt) override;
	/** centre at the lowest water level, inner and outer radius when full, how far it rises, outer radius when nearly empty */ void Set(const FVector& C,float In,float Out,float Rise,float OutLow);
	void Stir(const FVector& P,float R,float Speed);   // a blow downwards on the surface
	float Surface(const FVector2D& P) const;           // world height of the water there
	bool Inside(const FVector& P,float R) const;
	/** a falling drop: true if water swallowed it (and it left its ring) */ static bool Swallow(const FVector& P,const FVector& V); virtual void BeginPlay() override; virtual void EndPlay(const EEndPlayReason::Type R) override;
	float Sip=1.14f; float Fill=0,Depth=1,Wading=0; int32 Splashes=0; float Peak=0;
private:
	static constexpr int32 N=68; float Cell=36; FVector C=FVector::ZeroVector; float R0=0,R1=1000,RL=600,Rise=100,Acc=0,PipIn=0,Quiet=0; TArray<float> Hh,Vv,Bd,Bp; TArray<uint8> Ok; float OkR=-1;
	float Lvl() const; float Rad() const; void Step(float Dt); void Bodies(float Dt); void Draw();
	struct FFloat{TWeakObjectPtr<UPrimitiveComponent> P;}; TArray<FFloat> Things; float LookT=0,SipT=0,HopT=0;
	UPROPERTY() TObjectPtr<class UProceduralMeshComponent> Skin; float Clock=0;
};
