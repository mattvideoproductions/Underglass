#pragma once
#include "Critter.h"
#include "Small.generated.h"
class UInstancedStaticMeshComponent;

/** A plant on a spring: leans from the touch, rings back. Some answer: mint gives frost when crushed, a balsam pod bursts. */
UCLASS() class UNDERGLASS_API APlant : public AYield
{
	GENERATED_BODY()
public:
	APlant(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; virtual void Load(const FVector& P,const FVector& I,float Dt) override; virtual FVector SurfaceVelocity(const FVector& P) const override;
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Mesh; UPROPERTY(EditAnywhere,BlueprintReadWrite) FString Kind; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Valves; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Seeds;
protected:
	FVector2D L=FVector2D::ZeroVector,LV=FVector2D::ZeroVector,LF=FVector2D::ZeroVector; FQuat HomeR; float High=300,Open=0,OpenV=0,Cool=0,T=0; struct FSeed{FVector P=FVector::ZeroVector,V=FVector::ZeroVector;bool On=false;}; TArray<FSeed> Fly;
};
/** The dandelion: every parachute is its own body. Touch it and they lift off; they steer on the air the jelly moves. */
UCLASS() class UNDERGLASS_API ASeedClock : public APlant
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override; int32 Gone=0;
private:
	struct FS{FTransform Rel;FVector P,V;FQuat Q;float S,T,Ph;int32 K,I;uint8 St;}; TArray<FS> S_; UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Isms; bool bBound=false; void Free(FS& s,const FVector& V);
};
/** Dewy silk as a real net of springs. It takes the jelly's speed and gives it back. Too fast or too cold and it tears; the spider mends it. */
UCLASS() class UNDERGLASS_API AWeb : public AActor
{
	GENERATED_BODY()
public:
	AWeb(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Radius=300; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Silk; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Beads;
	FVector Hub() const { return X.Num()?X[0]:GetActorLocation(); } FVector Shake=FVector::ZeroVector; float Energy=0; bool bTorn=false; float Catch=0;
private:
	TArray<FVector> X,Px,R; TArray<bool> Pin; struct FCn{int32 A,B;float L,K;bool Cut;}; TArray<FCn> C; TArray<float> Bead; float Mend=0,Quiet=0; int32 Rings=13,Spokes=20;
};
/** She sits at the hub, feels every shake through the threads, and goes to look. */
UCLASS() class UNDERGLASS_API ASpider : public ACritter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; UPROPERTY(EditAnywhere,BlueprintReadWrite) TObjectPtr<AWeb> Web;
private: FVector2D At=FVector2D::ZeroVector,To=FVector2D::ZeroVector; float Face=0;
};
/** A working line of ants. They step round you, scatter from a landing, and find the line again. */
UCLASS() class UNDERGLASS_API AAnts : public AActor
{
	GENERATED_BODY()
public:
	AAnts(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; UPROPERTY(EditAnywhere,BlueprintReadWrite) TArray<FVector> Path; UPROPERTY(EditAnywhere,BlueprintReadWrite) int32 Count=36; UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Isms;
private:
	struct FAnt{float S,Off,OffV,Sp,Gait,Fear,Ph;int8 Dir;bool Crumb;}; TArray<FAnt> A; TArray<FVector> Pt,Nr; float Len=0; bool bBound=false; void Put(int32 M,int32 I,const FTransform& T);
};
UCLASS() class UNDERGLASS_API ALadybird : public ACritter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override;
private: float Fly=0,Len=1,Op=0; FVector A0,B0; void Up(const FVector& From);
};
/** Pale moth of the underworks. It loves one thing, and for half a minute that can be you. */
UCLASS() class UNDERGLASS_API AMoth : public ACritter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override;
private: FVector V=FVector::ZeroVector; float Rest=0,Fold=0;
};
/** Comes up out of the compost, thinks about it, goes back down. Feels landings through the ground. */
UCLASS() class UNDERGLASS_API AWorm : public ACritter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; UPROPERTY(EditAnywhere,BlueprintReadWrite) float Range=420;
private: float S=0,Sp=0,Wait=2,R=190; FVector C,F; bool bBound=false,bOut=false; FVector On(float s,FVector& Tan,FVector& Up) const;
};
UCLASS() class UNDERGLASS_API AWatch : public ACritter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void Struck(const FVector& P,const FVector& V,float S,bool F) override;
private: float Ang=0,Show=0,Beat=0;
};
/** Sticky paddles that slowly close on whatever lands. Clench to slip out. */
UCLASS() class UNDERGLASS_API ASundew : public AYield
{
	GENERATED_BODY()
public:
	ASundew(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Rosette; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Pad;
private: TArray<FQuat> R0; TArray<float> Cl; float Held=0,Free=0;
};
