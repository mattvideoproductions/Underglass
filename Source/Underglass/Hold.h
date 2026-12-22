#pragma once
#include "GameFramework/Actor.h"
#include "Hold.generated.h"
class AJelly; class UStaticMeshComponent;

/** Things swallowed into the gel. They float where you can see them, make you heavier, and leave as shots. */
UCLASS() class UNDERGLASS_API AHold : public AActor
{
	GENERATED_BODY()
public:
	AHold(); static AHold* Get(const UWorld* W); virtual void Tick(float Dt) override; virtual void EndPlay(const EEndPlayReason::Type R) override;
	struct FItem{TWeakObjectPtr<UStaticMeshComponent> C;FVector P,V,Slot;FQuat Q,Dq;float R=20,M=1,Age=0,Vol=0;bool bSpeck=false;};
	struct FShot{TWeakObjectPtr<UStaticMeshComponent> C;FVector P;float T=0,R=20,M=1;TArray<TWeakObjectPtr<AActor>> Hit;};
	TArray<FItem> Items; TArray<FShot> Shots; int32 Fired=0,Landed=0;
	/** Loose, small enough and simulating: the rule for what can be held. */
	bool CanHold(const UStaticMeshComponent* C,float Size) const; bool Take(UStaticMeshComponent* C); void Fire(const FVector& V); void DropAll();
	float Weight() const; FVector FireVelocity(const AJelly* J) const; UStaticMeshComponent* Last() const;
private:
	void Free(FItem& I,const FVector& At,const FVector& V); TWeakObjectPtr<AJelly> J; float Cool=0; FVector LastV=FVector::ZeroVector;
};
