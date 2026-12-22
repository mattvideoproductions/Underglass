#pragma once
#include "Living.h"
#include "Chimes.generated.h"
class UStaticMeshComponent; class UStaticMesh; class UInstancedStaticMeshComponent; class AJelly;

/** Five little pots hung from a bent rod. Each is its own pendulum; the lath above says which tune they want. */
UCLASS() class UNDERGLASS_API AChimes : public AYield
{
	GENERATED_BODY()
public:
	AChimes(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	virtual FVector SurfaceVelocity(const FVector& P) const override; virtual void Load(const FVector& P,const FVector& I,float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float Speed,bool bFrost) override;
	// readings for the bot
	int32 Hung=0,LastNote=0, Count[5]={0,0,0,0,0}, Progress=0, BadNum=0; bool bSolved=false; float MaxAngle=0; double CostSum=0; int32 CostN=0; float CostWorst=0;
	FVector BobAt(int32 I) const;
private:
	struct FPot
	{
		FVector Pivot=FVector::ZeroVector; FVector2D Q=FVector2D::ZeroVector,W=FVector2D::ZeroVector; float Len=200,Lt=150,R=50,H=90,Mass=10,Z=0,ZV=0,Yaw=0,YawV=0,LastRing=-9,LastCount=-9; bool bTouch=false,bWet=true; float Glow=0; TObjectPtr<class UPointLightComponent> Light=nullptr; FVector2D C=FVector2D::ZeroVector,CW=FVector2D::ZeroVector;
		TObjectPtr<UStaticMeshComponent> Pot=nullptr,Twine=nullptr,Clap=nullptr,Nut=nullptr;
	};
	TArray<FPot> Pots; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Keep; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Pegs; TArray<FVector> PegHome; TArray<float> Hop;
	struct FNote{int32 P;float T;}; TArray<FNote> Hist; TWeakObjectPtr<AJelly> J;
	struct FDrop{FVector P,V;float R,Wait;bool Live;}; TArray<FDrop> Drops; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Water;
	float Clock=0, Breeze=4, SongT=-1, FloorZ=0; int32 SongAt=0, BreezeAt=0; bool bQuiet=false;
	UStaticMeshComponent* Part(UStaticMesh* M,const FVector& At,bool bSolid);
	FVector BobVel(const FPot& P) const; FQuat Tilt(const FPot& P) const; void Push(FPot& P,const FVector& Dv); void Ring(int32 I,float Speed,bool bPlayed); void Note(int32 I); void Solve(); void Shower(float Dt); void Place(FPot& P); void Drip(int32 I); void Foxfire(FPot& P);
};
