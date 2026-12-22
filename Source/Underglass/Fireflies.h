#pragma once
#include "GameFramework/Actor.h"
#include "Jelly.h"
#include "Fireflies.generated.h"
class UStaticMeshComponent; class UInstancedStaticMeshComponent; class UPointLightComponent; class AUGProp; class AMushroom;

/** A jam jar on its side in the dark, corked, with two dozen fireflies in it. Let them out and they keep you company. */
UCLASS() class UNDERGLASS_API AFireflies : public AActor
{
	GENERATED_BODY()
public:
	AFireflies(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	bool bOpen=false; int32 Out=0, Settled=0; float Company=0, MeanDist=0, CorkHit=0; FVector Visit() const; double CostSum=0; int32 CostN=0; float CostWorst=0;
private:
	enum : uint8 { Caged, Flying, Landing, Landed, Sitting };
	struct FFly{FVector P=FVector::ZeroVector,V=FVector::ZeroVector,Goal=FVector::ZeroVector,Up=FVector::UpVector;float Phase=0,Period=3,S=0,A=0,Spin=1,Release=0,Flash=0;uint8 St=Caged;TWeakObjectPtr<AMushroom> Cap;};
	TArray<FFly> F; TWeakObjectPtr<AJelly> J;
	UPROPERTY() TObjectPtr<AUGProp> Jar; UPROPERTY() TObjectPtr<UStaticMeshComponent> Cork; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Trim;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Fly; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Rest; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Wing;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamp;
	FVector Mouth=FVector::ZeroVector,Axis=FVector::ForwardVector,LastDark=FVector::ZeroVector,PrevV=FVector::ZeroVector,Lean=FVector::ZeroVector;
	float Clock=0,Hurt=0,Hum=0,CorkW=0,CorkA=0,Call=-1,Sync=0,Again=0; bool bShattered=false,bWasClench=false,bBound=false; int32 Frame=0;
	void Open(const FVector& Vel); void Shatter(); void Settle(); bool Dark(const FVector& P) const; FVector Inside(const FFly& Y,FVector& Up) const;
};
